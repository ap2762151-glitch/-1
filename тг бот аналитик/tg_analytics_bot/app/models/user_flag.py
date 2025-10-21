from __future__ import annotations

from datetime import datetime
from sqlalchemy import Column, Integer, DateTime, UniqueConstraint

from . import Base


class UserFlag(Base):
    __tablename__ = "user_flags"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True, unique=True)
    trial_used_at = Column(DateTime, nullable=True, default=None)

    __table_args__ = (
        UniqueConstraint("user_id", name="uq_userflag_user"),
    )


