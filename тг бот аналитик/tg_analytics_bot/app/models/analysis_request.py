from __future__ import annotations

from datetime import datetime
from sqlalchemy import Integer, Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.sqlite import JSON

from . import Base


class AnalysisRequest(Base):
    __tablename__ = "analysis_requests"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    channel_username = Column(String(255), nullable=False)
    analysis_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    metrics = Column(JSON, nullable=True)
