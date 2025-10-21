from __future__ import annotations

from typing import Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.user import User


async def get_or_create_user(session: AsyncSession, telegram_id: int, username: Optional[str]) -> User:
    res = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = res.scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id, username=username or None, balance=0)
        session.add(user)
        await session.flush()
    else:
        if username and user.username != username:
            user.username = username
    return user


async def add_balance(session: AsyncSession, user: User, amount: int) -> None:
    user.balance = (user.balance or 0) + amount


async def spend_balance(session: AsyncSession, user: User, amount: int = 1) -> bool:
    if (user.balance or 0) >= amount:
        user.balance -= amount
        return True
    return False


async def add_spent(session: AsyncSession, user: User, amount_rub: float) -> None:
    user.total_spent = (user.total_spent or 0) + amount_rub
