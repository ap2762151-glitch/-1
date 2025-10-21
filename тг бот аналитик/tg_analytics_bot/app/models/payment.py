from __future__ import annotations

from datetime import datetime
from sqlalchemy import Integer, Column, DateTime, ForeignKey, String, Numeric

from . import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    provider = Column(String(50), default="yookassa", nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(10), default="RUB", nullable=False)
    product_code = Column(String(50), nullable=False)  # e.g., single_report, pack_5, pack_10
    external_id = Column(String(128), unique=True, nullable=True)  # YooKassa payment id
    status = Column(String(32), default="pending", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
