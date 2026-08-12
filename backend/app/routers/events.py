from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db

router = APIRouter(prefix="/api/events", tags=["audit-log"])


@router.get("", response_model=list[schemas.EventOut])
def list_events(
    entity_type: str | None = None,
    entity_id: str | None = None,
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(security.get_current_user),
):
    """Read-only view of the append-only event ledger -- the audit trail."""
    query = db.query(models.Event)
    if entity_type:
        query = query.filter(models.Event.entity_type == entity_type)
    if entity_id:
        query = query.filter(models.Event.entity_id == entity_id)
    return query.order_by(models.Event.timestamp.desc()).limit(limit).all()
