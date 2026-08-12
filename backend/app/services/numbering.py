from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import models


def next_customer_code(db: Session) -> str:
    count = db.query(func.count(models.Customer.id)).scalar() or 0
    return f"CUST-{count + 1:04d}"


def next_loan_number(db: Session) -> str:
    year = date.today().year
    count = db.query(func.count(models.Loan.id)).scalar() or 0
    return f"LN-{year}-{count + 1:04d}"


def next_receipt_number(db: Session) -> str:
    year = date.today().year
    count = db.query(func.count(models.Payment.id)).scalar() or 0
    return f"RCT-{year}-{count + 1:04d}"
