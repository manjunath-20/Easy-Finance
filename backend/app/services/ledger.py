"""
The event ledger: every mutating action in the system is written here.
This is the backbone of the audit log and enables full traceability,
as recommended in the project design (event-based finance ledger).
"""
import json
from sqlalchemy.orm import Session

from .. import models


def log_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    payload: dict,
    user: models.User | None = None,
) -> models.Event:
    event = models.Event(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload_json=json.dumps(payload, default=str),
        user_id=user.id if user else "",
        username=user.username if user else "system",
    )
    db.add(event)
    db.flush()  # get it committed alongside caller's transaction
    return event
