from __future__ import annotations

from datetime import datetime
from sqlalchemy import BigInteger, Column, Integer, String, DateTime, Numeric

from . import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, index=True, nullable=False)
    username = Column(String(255), nullable=True)
    balance = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    total_spent = Column(Numeric(10, 2), default=0, nullable=False)
