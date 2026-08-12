"""
Database models.

Design note on the event ledger
--------------------------------
Every mutating action in the system (loan created, payment received, due
date edited, receipt generated, payment reversed, etc.) is written as an
immutable row in `events` in addition to updating the "current state"
tables (customers/loans/payments). This gives:

  - A full audit trail with no possibility of silently losing history
  - The ability to reconstruct "what did this loan look like on date X"
  - A natural feed for the audit log screen and for future analytics

Payments themselves are never deleted -- see Payment.is_reversed.
"""
import enum
import uuid
from datetime import datetime, date

from sqlalchemy import (
    String, Integer, Float, Date, DateTime, ForeignKey, Boolean, Text, Enum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class UserRole(str, enum.Enum):
    admin = "admin"
    staff = "staff"
    accountant = "accountant"


class InterestType(str, enum.Enum):
    simple = "simple"          # linear: P * r * t
    monthly = "monthly"        # simple interest computed per calendar month
    flat = "flat"               # interest fixed on original principal for full term
    compound = "compound"       # compounds per period
    interest_free = "interest_free"


class InstallmentType(str, enum.Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"
    quarterly = "quarterly"
    one_time = "one_time"


class LoanStatus(str, enum.Enum):
    active = "active"
    closed = "closed"
    overdue = "overdue"
    cancelled = "cancelled"


class CustomerStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    blacklisted = "blacklisted"


class PaymentMode(str, enum.Enum):
    cash = "cash"
    bank_transfer = "bank_transfer"
    upi = "upi"
    cheque = "cheque"
    other = "other"


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    username: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    full_name: Mapped[str] = mapped_column(String, default="")
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.admin)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    customer_code: Mapped[str] = mapped_column(String, unique=True, index=True)  # human-friendly e.g. CUST-0001

    name: Mapped[str] = mapped_column(String, index=True)
    phone: Mapped[str] = mapped_column(String, index=True, default="")
    alternate_phone: Mapped[str] = mapped_column(String, default="")
    father_husband_name: Mapped[str] = mapped_column(String, default="")
    address: Mapped[str] = mapped_column(Text, default="")
    village: Mapped[str] = mapped_column(String, index=True, default="")
    occupation: Mapped[str] = mapped_column(String, default="")
    photo_path: Mapped[str] = mapped_column(String, default="")
    aadhaar: Mapped[str] = mapped_column(String, index=True, default="")
    pan: Mapped[str] = mapped_column(String, index=True, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[CustomerStatus] = mapped_column(Enum(CustomerStatus), default=CustomerStatus.active)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    loans: Mapped[list["Loan"]] = relationship(back_populates="customer")
    documents: Mapped[list["Document"]] = relationship(back_populates="customer")


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    loan_number: Mapped[str] = mapped_column(String, unique=True, index=True)  # e.g. LN-2026-0001
    customer_id: Mapped[str] = mapped_column(String, ForeignKey("customers.id"), index=True)

    principal: Mapped[float] = mapped_column(Float)
    interest_type: Mapped[InterestType] = mapped_column(Enum(InterestType))
    interest_rate: Mapped[float] = mapped_column(Float, default=0.0)  # % per annum unless noted
    compound_period_months: Mapped[int] = mapped_column(Integer, default=1)  # for compound interest

    loan_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date] = mapped_column(Date)

    installment_type: Mapped[InstallmentType] = mapped_column(Enum(InstallmentType), default=InstallmentType.monthly)
    purpose: Mapped[str] = mapped_column(String, default="")
    security: Mapped[str] = mapped_column(String, default="")  # collateral description

    penalty_rate_percent: Mapped[float] = mapped_column(Float, default=2.0)  # % per month overdue

    status: Mapped[LoanStatus] = mapped_column(Enum(LoanStatus), default=LoanStatus.active)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer: Mapped["Customer"] = relationship(back_populates="loans")
    payments: Mapped[list["Payment"]] = relationship(back_populates="loan", order_by="Payment.payment_date")


# ---------------------------------------------------------------------------
# Payments  (append-only: never physically deleted, only reversed)
# ---------------------------------------------------------------------------

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    receipt_number: Mapped[str] = mapped_column(String, unique=True, index=True)  # e.g. RCT-2026-0001
    loan_id: Mapped[str] = mapped_column(String, ForeignKey("loans.id"), index=True)

    amount: Mapped[float] = mapped_column(Float)
    principal_component: Mapped[float] = mapped_column(Float, default=0.0)
    interest_component: Mapped[float] = mapped_column(Float, default=0.0)
    penalty_component: Mapped[float] = mapped_column(Float, default=0.0)

    payment_date: Mapped[date] = mapped_column(Date)
    payment_mode: Mapped[PaymentMode] = mapped_column(Enum(PaymentMode), default=PaymentMode.cash)
    collector: Mapped[str] = mapped_column(String, default="")
    remarks: Mapped[str] = mapped_column(Text, default="")

    is_reversed: Mapped[bool] = mapped_column(Boolean, default=False)
    reversed_reason: Mapped[str] = mapped_column(Text, default="")
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_by: Mapped[str] = mapped_column(String, default="")  # user_id
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    loan: Mapped["Loan"] = relationship(back_populates="payments")


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------

class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    customer_id: Mapped[str] = mapped_column(String, ForeignKey("customers.id"), index=True)
    doc_type: Mapped[str] = mapped_column(String)  # aadhaar, pan, agreement, photo, cheque, promissory_note
    file_name: Mapped[str] = mapped_column(String)
    file_path: Mapped[str] = mapped_column(String)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    customer: Mapped["Customer"] = relationship(back_populates="documents")


# ---------------------------------------------------------------------------
# Event Ledger  (the audit trail / event-sourcing backbone)
# ---------------------------------------------------------------------------

class Event(Base):
    """
    Immutable append-only log of everything that happens in the system.
    entity_type is e.g. 'loan' | 'payment' | 'customer' | 'auth'
    payload is a JSON string with a snapshot of relevant before/after data.
    """
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    action: Mapped[str] = mapped_column(String, index=True)          # e.g. "loan.created", "payment.reversed"
    entity_type: Mapped[str] = mapped_column(String, index=True)
    entity_id: Mapped[str] = mapped_column(String, index=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    user_id: Mapped[str] = mapped_column(String, default="", index=True)
    username: Mapped[str] = mapped_column(String, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
