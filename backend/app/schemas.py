from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

from .models import (
    UserRole, InterestType, InstallmentType, LoanStatus, CustomerStatus, PaymentMode
)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str = ""
    role: UserRole = UserRole.admin


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    username: str
    full_name: str
    role: UserRole
    is_active: bool


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

class CustomerCreate(BaseModel):
    name: str
    phone: str = ""
    alternate_phone: str = ""
    father_husband_name: str = ""
    address: str = ""
    village: str = ""
    occupation: str = ""
    photo_path: str = ""
    aadhaar: str = ""
    pan: str = ""
    notes: str = ""
    status: CustomerStatus = CustomerStatus.active


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    father_husband_name: Optional[str] = None
    address: Optional[str] = None
    village: Optional[str] = None
    occupation: Optional[str] = None
    photo_path: Optional[str] = None
    aadhaar: Optional[str] = None
    pan: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[CustomerStatus] = None


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    customer_code: str
    name: str
    phone: str
    alternate_phone: str
    father_husband_name: str
    address: str
    village: str
    occupation: str
    photo_path: str
    aadhaar: str
    pan: str
    notes: str
    status: CustomerStatus
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

class LoanCreate(BaseModel):
    customer_id: str
    principal: float
    interest_type: InterestType
    interest_rate: float = 0.0
    compound_period_months: int = 1
    loan_date: date
    due_date: date
    installment_type: InstallmentType = InstallmentType.monthly
    purpose: str = ""
    security: str = ""
    penalty_rate_percent: float = 2.0


class LoanUpdate(BaseModel):
    due_date: Optional[date] = None
    interest_rate: Optional[float] = None
    installment_type: Optional[InstallmentType] = None
    purpose: Optional[str] = None
    security: Optional[str] = None
    penalty_rate_percent: Optional[float] = None
    status: Optional[LoanStatus] = None


class LoanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    loan_number: str
    customer_id: str
    principal: float
    interest_type: InterestType
    interest_rate: float
    compound_period_months: int
    loan_date: date
    due_date: date
    installment_type: InstallmentType
    purpose: str
    security: str
    penalty_rate_percent: float
    status: LoanStatus
    created_at: datetime


class LoanBalance(BaseModel):
    """Computed, as-of-today snapshot -- not stored, always derived fresh."""
    loan_id: str
    principal: float
    interest_accrued: float
    penalty_accrued: float
    total_paid: float
    principal_paid: float
    outstanding_principal: float
    outstanding_total: float
    is_overdue: bool
    days_overdue: int


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------

class PaymentCreate(BaseModel):
    loan_id: str
    amount: float
    payment_date: date
    payment_mode: PaymentMode = PaymentMode.cash
    collector: str = ""
    remarks: str = ""


class PaymentReverse(BaseModel):
    reason: str


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    receipt_number: str
    loan_id: str
    amount: float
    principal_component: float
    interest_component: float
    penalty_component: float
    payment_date: date
    payment_mode: PaymentMode
    collector: str
    remarks: str
    is_reversed: bool
    reversed_reason: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Dashboard / Reports
# ---------------------------------------------------------------------------

class DashboardSummary(BaseModel):
    total_customers: int
    total_active_loans: int
    total_principal_disbursed: float
    total_collected: float
    total_pending: float
    todays_due_count: int
    this_week_due_count: int
    overdue_customers_count: int
    interest_earned: float
    collection_rate_percent: float


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    action: str
    entity_type: str
    entity_id: str
    payload_json: str
    username: str
    timestamp: datetime
