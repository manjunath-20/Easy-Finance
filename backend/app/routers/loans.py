from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db
from ..services.ledger import log_event
from ..services.numbering import next_loan_number
from ..services.interest_engine import compute_loan_balance

router = APIRouter(prefix="/api/loans", tags=["loans"])


def _balance_for_loan(loan: models.Loan, as_of: date | None = None) -> schemas.LoanBalance:
    payments = [
        {"amount": p.amount, "is_reversed": p.is_reversed} for p in loan.payments
    ]
    result = compute_loan_balance(
        principal=loan.principal,
        interest_type=loan.interest_type.value,
        annual_rate_percent=loan.interest_rate,
        loan_date=loan.loan_date,
        due_date=loan.due_date,
        compound_period_months=loan.compound_period_months,
        penalty_rate_percent=loan.penalty_rate_percent,
        payments=payments,
        as_of=as_of,
    )
    return schemas.LoanBalance(loan_id=loan.id, **result.__dict__)


@router.get("", response_model=list[schemas.LoanOut])
def list_loans(
    customer_id: str | None = None,
    status_filter: models.LoanStatus | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(security.get_current_user),
):
    query = db.query(models.Loan)
    if customer_id:
        query = query.filter(models.Loan.customer_id == customer_id)
    if status_filter:
        query = query.filter(models.Loan.status == status_filter)
    return query.order_by(models.Loan.created_at.desc()).all()


@router.get("/{loan_id}", response_model=schemas.LoanOut)
def get_loan(loan_id: str, db: Session = Depends(get_db),
             current_user: models.User = Depends(security.get_current_user)):
    loan = db.query(models.Loan).get(loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return loan


@router.get("/{loan_id}/balance", response_model=schemas.LoanBalance)
def get_loan_balance(loan_id: str, db: Session = Depends(get_db),
                      current_user: models.User = Depends(security.get_current_user)):
    loan = db.query(models.Loan).get(loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return _balance_for_loan(loan)


@router.post("", response_model=schemas.LoanOut, status_code=201)
def create_loan(payload: schemas.LoanCreate, db: Session = Depends(get_db),
                 current_user: models.User = Depends(security.get_current_user)):
    customer = db.query(models.Customer).get(payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    if payload.due_date <= payload.loan_date:
        raise HTTPException(status_code=400, detail="Due date must be after loan date")

    loan = models.Loan(loan_number=next_loan_number(db), **payload.model_dump())
    db.add(loan)
    db.flush()
    log_event(db, action="loan.created", entity_type="loan", entity_id=loan.id,
              payload=payload.model_dump(mode="json"), user=current_user)
    db.commit()
    db.refresh(loan)
    return loan


@router.put("/{loan_id}", response_model=schemas.LoanOut)
def update_loan(loan_id: str, payload: schemas.LoanUpdate, db: Session = Depends(get_db),
                 current_user: models.User = Depends(security.get_current_user)):
    loan = db.query(models.Loan).get(loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    changes = payload.model_dump(exclude_unset=True)
    before = {k: getattr(loan, k) for k in changes}
    for field, value in changes.items():
        setattr(loan, field, value)
    db.flush()
    log_event(db, action="loan.updated", entity_type="loan", entity_id=loan.id,
              payload={"before": before, "after": changes}, user=current_user)
    db.commit()
    db.refresh(loan)
    return loan


@router.post("/{loan_id}/cancel", response_model=schemas.LoanOut)
def cancel_loan(loan_id: str, reason: str = "", db: Session = Depends(get_db),
                 current_user: models.User = Depends(security.require_role(models.UserRole.admin))):
    loan = db.query(models.Loan).get(loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.payments:
        raise HTTPException(status_code=400, detail="Cannot cancel a loan that already has payments recorded")

    loan.status = models.LoanStatus.cancelled
    db.flush()
    log_event(db, action="loan.cancelled", entity_type="loan", entity_id=loan.id,
              payload={"reason": reason}, user=current_user)
    db.commit()
    db.refresh(loan)
    return loan
