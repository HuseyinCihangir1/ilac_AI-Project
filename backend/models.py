import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class Medication(Base):
    __tablename__ = "medications"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    dosage = Column(String(50), default="")
    category = Column(String(50), default="")
    instructions = Column(String(50), default="Farketmez")  # Aç karnına, Tok karnına, Yemekle birlikte, Farketmez
    times = Column(String(100), default="09:00")  # Comma-separated: "09:00, 21:00"
    notes = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to dose logs
    dose_logs = relationship("DoseLog", back_populates="medication", cascade="all, delete-orphan")


class DoseLog(Base):
    __tablename__ = "dose_logs"

    id = Column(Integer, primary_key=True, index=True)
    medication_id = Column(Integer, ForeignKey("medications.id", ondelete="CASCADE"), nullable=False)
    scheduled_date = Column(String(10), nullable=False)  # Format: "YYYY-MM-DD"
    scheduled_time = Column(String(5), nullable=False)   # Format: "HH:MM"
    status = Column(String(20), default="BEKLIYOR")      # "BEKLIYOR", "ALINDI"
    taken_at = Column(DateTime, nullable=True)

    # Relationship to medication
    medication = relationship("Medication", back_populates="dose_logs")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), unique=True, index=True, nullable=False)
    name = Column(String(100), default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

