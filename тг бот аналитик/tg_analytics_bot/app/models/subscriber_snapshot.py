from __future__ import annotations

from datetime import date
from sqlalchemy import Integer, Column, String, Date, BigInteger, UniqueConstraint

from . import Base


class SubscriberSnapshot(Base):
    __tablename__ = "subscriber_snapshots"
    __table_args__ = (
        UniqueConstraint("channel_username", "snapshot_date", name="uq_channel_date"),
    )

    id = Column(Integer, primary_key=True)
    channel_username = Column(String(255), index=True, nullable=False)
    snapshot_date = Column(Date, index=True, nullable=False)
    subscribers_count = Column(BigInteger, nullable=False)
