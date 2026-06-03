from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


class DoseLog(Base):
    __tablename__ = "dose_logs"

    id = Column(Integer, primary_key=True, index=True)
    medication_id = Column(Integer, ForeignKey("medications.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    scheduled_time = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)  # 'taken', 'missed', 'ignored'

    user = relationship("User", back_populates="dose_logs")
    medication = relationship("Medication", back_populates="dose_logs")

    # Optimization: composite index on user_id + scheduled_time
    __table_args__ = (
        Index("ix_dose_logs_user_scheduled", "user_id", "scheduled_time"),
    )
