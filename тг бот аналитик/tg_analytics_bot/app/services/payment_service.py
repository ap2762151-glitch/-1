from __future__ import annotations

import uuid
from typing import Optional, Tuple
import os

from yookassa import Configuration, Payment as YooPayment

# Pricing in RUB and report credits
PRICING = {
    "single_report": (99, 1),
    "pack_5": (399, 5),
    "pack_10": (699, 10),
}


def _configure_yookassa() -> None:
    shop_id = os.getenv("YUKASSA_SHOP_ID")
    secret_key = os.getenv("YUKASSA_SECRET_KEY")
    if not shop_id or not secret_key:
        raise RuntimeError("YooKassa credentials are missing in env")
    Configuration.account_id = shop_id
    Configuration.secret_key = secret_key


def get_price(product_code: str) -> Tuple[int, int]:
    if product_code not in PRICING:
        raise ValueError("Unknown product code")
    return PRICING[product_code]


async def create_payment_link(user_id: int, product_code: str, return_url: Optional[str] = None) -> tuple[str, str]:
    _configure_yookassa()
    amount_rub, credits = get_price(product_code)

    idempotence_key = str(uuid.uuid4())
    description = f"Channel Analytics Bot: {product_code} ({credits} credits)"

    base_url = os.getenv("PUBLIC_BASE_URL", "https://t.me/")
    finish_url = return_url or f"{base_url.rstrip('/')}/payment/thanks"

    payment = YooPayment.create({
        "amount": {"value": f"{amount_rub:.2f}", "currency": "RUB"},
        "confirmation": {"type": "redirect", "return_url": finish_url},
        "capture": True,
        "description": description,
        "metadata": {"user_id": user_id, "product_code": product_code},
    }, idempotence_key)

    payment_id = payment.id
    confirmation_url = payment.confirmation.confirmation_url  # type: ignore[attr-defined]
    return payment_id, confirmation_url


async def check_payment(payment_id: str) -> bool:
    _configure_yookassa()
    payment = YooPayment.find_one(payment_id)
    return str(payment.status).lower() == "succeeded"
