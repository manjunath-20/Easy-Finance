from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from .. import models, schemas, security
from ..database import get_db
from ..services.ledger import log_event
from ..services.numbering import next_customer_code

router = APIRouter(prefix="/api/customers", tags=["customers"])


@router.get("", response_model=list[schemas.CustomerOut])
def list_customers(
    q: str | None = Query(None, description="Search by name, phone, aadhaar, or village"),
    status_filter: models.CustomerStatus | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(security.get_current_user),
):
    query = db.query(models.Customer)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                models.Customer.name.ilike(like),
                models.Customer.phone.ilike(like),
                models.Customer.aadhaar.ilike(like),
                models.Customer.village.ilike(like),
                models.Customer.customer_code.ilike(like),
            )
        )
    if status_filter:
        query = query.filter(models.Customer.status == status_filter)
    return query.order_by(models.Customer.created_at.desc()).all()


@router.get("/{customer_id}", response_model=schemas.CustomerOut)
def get_customer(customer_id: str, db: Session = Depends(get_db),
                  current_user: models.User = Depends(security.get_current_user)):
    customer = db.query(models.Customer).get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.post("", response_model=schemas.CustomerOut, status_code=201)
def create_customer(payload: schemas.CustomerCreate, db: Session = Depends(get_db),
                     current_user: models.User = Depends(security.get_current_user)):
    customer = models.Customer(customer_code=next_customer_code(db), **payload.model_dump())
    db.add(customer)
    db.flush()
    log_event(db, action="customer.created", entity_type="customer", entity_id=customer.id,
              payload=payload.model_dump(mode="json"), user=current_user)
    db.commit()
    db.refresh(customer)
    return customer


@router.put("/{customer_id}", response_model=schemas.CustomerOut)
def update_customer(customer_id: str, payload: schemas.CustomerUpdate, db: Session = Depends(get_db),
                     current_user: models.User = Depends(security.get_current_user)):
    customer = db.query(models.Customer).get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    changes = payload.model_dump(exclude_unset=True)
    before = {k: getattr(customer, k) for k in changes}
    for field, value in changes.items():
        setattr(customer, field, value)
    db.flush()
    log_event(db, action="customer.updated", entity_type="customer", entity_id=customer.id,
              payload={"before": before, "after": changes}, user=current_user)
    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: str, db: Session = Depends(get_db),
                     current_user: models.User = Depends(security.require_role(models.UserRole.admin))):
    customer = db.query(models.Customer).get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    active_loans = [l for l in customer.loans if l.status == models.LoanStatus.active]
    if active_loans:
        raise HTTPException(status_code=400, detail="Cannot delete a customer with active loans")

    # Soft-delete pattern: we mark inactive rather than physically deleting,
    # to preserve historical loan/payment records tied to this customer.
    customer.status = models.CustomerStatus.inactive
    db.flush()
    log_event(db, action="customer.deleted", entity_type="customer", entity_id=customer.id,
              payload={"name": customer.name}, user=current_user)
    db.commit()
    return None
