from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db
from ..services.interest_engine import compute_loan_balance

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=schemas.DashboardSummary)
def summary(db: Session = Depends(get_db),
            current_user: models.User = Depends(security.get_current_user)):
    today = date.today()
    week_end = today + timedelta(days=7)

    total_customers = db.query(models.Customer).filter(
        models.Customer.status == models.CustomerStatus.active
    ).count()

    active_loans = db.query(models.Loan).filter(
        models.Loan.status.in_([models.LoanStatus.active, models.LoanStatus.overdue])
    ).all()
    all_loans = db.query(models.Loan).all()

    total_principal_disbursed = sum(l.principal for l in all_loans)

    total_collected = 0.0
    total_interest_earned = 0.0
    total_pending = 0.0
    todays_due_count = 0
    week_due_count = 0
    overdue_customer_ids = set()

    for loan in all_loans:
        payments = [{"amount": p.amount, "is_reversed": p.is_reversed} for p in loan.payments]
        total_collected += sum(p["amount"] for p in payments if not p["is_reversed"])

        if loan.status in (models.LoanStatus.active, models.LoanStatus.overdue):
            balance = compute_loan_balance(
                principal=loan.principal,
                interest_type=loan.interest_type.value,
                annual_rate_percent=loan.interest_rate,
                loan_date=loan.loan_date,
                due_date=loan.due_date,
                compound_period_months=loan.compound_period_months,
                penalty_rate_percent=loan.penalty_rate_percent,
                payments=payments,
                as_of=today,
            )
            total_interest_earned += balance.interest_accrued
            total_pending += balance.outstanding_total
            if balance.is_overdue:
                overdue_customer_ids.add(loan.customer_id)

        if loan.due_date == today:
            todays_due_count += 1
        if today <= loan.due_date <= week_end:
            week_due_count += 1

    collection_rate = 0.0
    total_expected = total_collected + total_pending
    if total_expected > 0:
        collection_rate = round((total_collected / total_expected) * 100, 2)

    return schemas.DashboardSummary(
        total_customers=total_customers,
        total_active_loans=len(active_loans),
        total_principal_disbursed=round(total_principal_disbursed, 2),
        total_collected=round(total_collected, 2),
        total_pending=round(total_pending, 2),
        todays_due_count=todays_due_count,
        this_week_due_count=week_due_count,
        overdue_customers_count=len(overdue_customer_ids),
        interest_earned=round(total_interest_earned, 2),
        collection_rate_percent=collection_rate,
    )
