from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db
from ..services.ledger import log_event
from ..services.numbering import next_receipt_number
from ..services.interest_engine import compute_loan_balance
from ..services.receipt_pdf import generate_receipt_pdf

router = APIRouter(prefix="/api/payments", tags=["payments"])


def _allocate_components(loan: models.Loan, amount: float, payment_date):
    """
    Work out how much of this payment covers penalty / interest / principal,
    based on the balance as of the payment date (before this payment).
    """
    existing_payments = [
        {"amount": p.amount, "is_reversed": p.is_reversed} for p in loan.payments
    ]
    balance = compute_loan_balance(
        principal=loan.principal,
        interest_type=loan.interest_type.value,
        annual_rate_percent=loan.interest_rate,
        loan_date=loan.loan_date,
        due_date=loan.due_date,
        compound_period_months=loan.compound_period_months,
        penalty_rate_percent=loan.penalty_rate_percent,
        payments=existing_payments,
        as_of=payment_date,
    )
    outstanding_penalty = max(balance.penalty_accrued - 0, 0.0)  # penalty not yet reduced by this payment
    outstanding_interest = max(balance.interest_accrued - max(balance.total_paid - balance.principal_paid, 0), 0.0)

    remaining = amount
    penalty_component = round(min(remaining, outstanding_penalty), 2)
    remaining -= penalty_component
    interest_component = round(min(remaining, max(outstanding_interest, 0.0)), 2)
    remaining -= interest_component
    principal_component = round(min(remaining, balance.outstanding_principal), 2)
    remaining -= principal_component
    # Any leftover (overpayment) is credited to principal too
    principal_component = round(principal_component + max(remaining, 0), 2)

    return principal_component, interest_component, penalty_component


@router.get("/loan/{loan_id}", response_model=list[schemas.PaymentOut])
def payment_history(loan_id: str, db: Session = Depends(get_db),
                     current_user: models.User = Depends(security.get_current_user)):
    loan = db.query(models.Loan).get(loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return sorted(loan.payments, key=lambda p: p.payment_date)


@router.post("", response_model=schemas.PaymentOut, status_code=201)
def receive_payment(payload: schemas.PaymentCreate, db: Session = Depends(get_db),
                     current_user: models.User = Depends(security.get_current_user)):
    loan = db.query(models.Loan).get(payload.loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status == models.LoanStatus.cancelled:
        raise HTTPException(status_code=400, detail="Cannot record a payment against a cancelled loan")
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="Payment amount must be positive")

    principal_c, interest_c, penalty_c = _allocate_components(loan, payload.amount, payload.payment_date)

    payment = models.Payment(
        receipt_number=next_receipt_number(db),
        loan_id=loan.id,
        amount=payload.amount,
        principal_component=principal_c,
        interest_component=interest_c,
        penalty_component=penalty_c,
        payment_date=payload.payment_date,
        payment_mode=payload.payment_mode,
        collector=payload.collector,
        remarks=payload.remarks,
        created_by=current_user.id,
    )
    db.add(payment)
    db.flush()

    log_event(db, action="payment.received", entity_type="payment", entity_id=payment.id,
              payload={"loan_id": loan.id, "amount": payload.amount, "receipt_number": payment.receipt_number},
              user=current_user)

    # Auto-close the loan if fully paid off
    updated_payments = [{"amount": p.amount, "is_reversed": p.is_reversed} for p in loan.payments] + \
                        [{"amount": payment.amount, "is_reversed": False}]
    new_balance = compute_loan_balance(
        principal=loan.principal,
        interest_type=loan.interest_type.value,
        annual_rate_percent=loan.interest_rate,
        loan_date=loan.loan_date,
        due_date=loan.due_date,
        compound_period_months=loan.compound_period_months,
        penalty_rate_percent=loan.penalty_rate_percent,
        payments=updated_payments,
    )
    if new_balance.outstanding_total <= 0 and loan.status != models.LoanStatus.closed:
        loan.status = models.LoanStatus.closed
        log_event(db, action="loan.closed", entity_type="loan", entity_id=loan.id,
                   payload={"closed_via_payment": payment.id}, user=current_user)

    db.commit()
    db.refresh(payment)
    return payment


@router.get("/{payment_id}/receipt")
def download_receipt(payment_id: str, db: Session = Depends(get_db),
                      current_user: models.User = Depends(security.get_current_user)):
    payment = db.query(models.Payment).get(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    loan = payment.loan
    customer = loan.customer

    pdf_path = generate_receipt_pdf(payment, loan, customer)
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"{payment.receipt_number}.pdf",
    )


@router.post("/{payment_id}/reverse", response_model=schemas.PaymentOut)
def reverse_payment(payment_id: str, payload: schemas.PaymentReverse, db: Session = Depends(get_db),
                     current_user: models.User = Depends(security.require_role(
                         models.UserRole.admin, models.UserRole.accountant))):
    """
    Payments are never physically deleted -- this flips is_reversed so the
    record stays visible in history but no longer counts toward balance.
    """
    payment = db.query(models.Payment).get(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.is_reversed:
        raise HTTPException(status_code=400, detail="Payment is already reversed")

    from datetime import datetime
    payment.is_reversed = True
    payment.reversed_reason = payload.reason
    payment.reversed_at = datetime.utcnow()

    loan = payment.loan
    if loan.status == models.LoanStatus.closed:
        loan.status = models.LoanStatus.active  # reopen if reversal creates outstanding balance again

    db.flush()
    log_event(db, action="payment.reversed", entity_type="payment", entity_id=payment.id,
              payload={"reason": payload.reason, "amount": payment.amount}, user=current_user)
    db.commit()
    db.refresh(payment)
    return payment
