from __future__ import annotations

from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from typing import Any

from ..models import get_async_session
from sqlalchemy import select
from ..models.payment import Payment
from ..services.payment_service import PRICING
from ..services.user_service import add_balance, add_spent

app = FastAPI()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


class YooObjectAmount(BaseModel):
    value: str
    currency: str


class YooObject(BaseModel):
    id: str
    status: str
    amount: YooObjectAmount
    description: str | None = None
    metadata: dict[str, Any] | None = None


class YooWebhook(BaseModel):
    type: str
    event: str | None = None
    object: YooObject


@app.post("/yookassa/webhook")
async def yookassa_webhook(req: Request) -> dict[str, str]:
    # YooKassa sends JSON with type: payment.succeeded, payment.canceled, etc.
    try:
        payload = await req.json()
        data = YooWebhook.model_validate(payload)
    except Exception:
        raise HTTPException(status_code=400, detail="invalid json")

    if data.type != "payment.succeeded":
        return {"status": "ignored"}

    payment_id = data.object.id
    product_code = None
    user_id_db = None
    if data.object.metadata:
        product_code = data.object.metadata.get("product_code")
        user_id_db = data.object.metadata.get("user_id")

    async for session in get_async_session():
        res = await session.execute(select(Payment).where(Payment.external_id == payment_id))
        p: Payment | None = res.scalar_one_or_none()
        if not p:
            # If payment not found, create it (optional). For now, reject.
            raise HTTPException(status_code=404, detail="payment not found")

        if p.status == "succeeded":
            return {"status": "already"}

        p.status = "succeeded"

        if product_code and product_code in PRICING and user_id_db:
            from ..models.user import User
            user_res = await session.execute(select(User).where(User.id == int(user_id_db)))
            user = user_res.scalar_one_or_none()
            if user:
                credits = PRICING[product_code][1]
                await add_balance(session, user, credits)
                try:
                    amount_value = float(data.object.amount.value)
                except Exception:
                    amount_value = float(p.amount)
                await add_spent(session, user, amount_value)
        await session.commit()

    return {"status": "ok"}
