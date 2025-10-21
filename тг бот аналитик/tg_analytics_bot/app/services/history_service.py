from __future__ import annotations

from datetime import date, timedelta
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.subscriber_snapshot import SubscriberSnapshot


async def upsert_today_snapshot(session: AsyncSession, username: str, subscribers_count: int) -> None:
    today = date.today()
    res = await session.execute(
        select(SubscriberSnapshot).where(
            SubscriberSnapshot.channel_username == username,
            SubscriberSnapshot.snapshot_date == today,
        )
    )
    row = res.scalar_one_or_none()
    if row is None:
        session.add(SubscriberSnapshot(
            channel_username=username,
            snapshot_date=today,
            subscribers_count=subscribers_count,
        ))
    else:
        row.subscribers_count = subscribers_count


async def compute_30d_growth(session: AsyncSession, username: str, current_count: int) -> Optional[int]:
    target_day = date.today() - timedelta(days=30)
    # Find the latest snapshot not later than target_day
    res = await session.execute(
        select(SubscriberSnapshot)
        .where(
            SubscriberSnapshot.channel_username == username,
            SubscriberSnapshot.snapshot_date <= target_day,
        )
        .order_by(SubscriberSnapshot.snapshot_date.desc())
        .limit(1)
    )
    prev = res.scalar_one_or_none()
    if not prev:
        return None
    return int(current_count - prev.subscribers_count)
