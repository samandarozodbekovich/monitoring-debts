import enum
from datetime import datetime
from typing import List, Optional
from database import Base
from sqlalchemy import String, ForeignKey, Float, DateTime, Boolean, Integer, Column
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy_utils import ChoiceType, CurrencyType


class DebtType(enum.Enum):
    OWED_TO = "owed_to" 
    OWED_BY = "owed_by"   


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[Optional[str]] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    debts: Mapped[List["Debt"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    settings: Mapped["UserSetting"] = relationship(back_populates="user", uselist=False)


class UserSetting(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    
    default_currency = Column(CurrencyType, default='UZS')
    language: Mapped[str] = mapped_column(String(5), default="uz")

    user: Mapped["User"] = relationship(back_populates="settings")

class Debt(Base):
    __tablename__ = "debts"

    DEBT_CHOICES = [
        (DebtType.OWED_TO.value, 'Berilgan qarz'),
        (DebtType.OWED_BY.value, 'Olingan qarz')
    ]

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    
    person_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    
    currency = Column(String(3), default='UZS') 
    debt_type = Column(ChoiceType(DEBT_CHOICES), nullable=False)
    
    description: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    reminder_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    is_settled: Mapped[bool] = mapped_column(Boolean, default=False)

    owner: Mapped["User"] = relationship(back_populates="debts")