from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db
from ..services.ledger import log_event

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/bootstrap", response_model=schemas.UserOut)
def bootstrap_admin(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Create the FIRST admin user. Only works when the users table is empty --
    prevents this endpoint from being used to create arbitrary accounts later.
    """
    existing = db.query(models.User).count()
    if existing > 0:
        raise HTTPException(status_code=400, detail="Admin already exists. Use /users to add more.")

    user = models.User(
        username=payload.username,
        password_hash=security.hash_password(payload.password),
        full_name=payload.full_name,
        role=models.UserRole.admin,
    )
    db.add(user)
    db.flush()
    log_event(db, action="user.bootstrapped", entity_type="user", entity_id=user.id,
              payload={"username": user.username}, user=user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=schemas.Token)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == payload.username).first()
    if not user or not security.verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

    token = security.create_access_token({"sub": user.id})
    log_event(db, action="user.login", entity_type="user", entity_id=user.id,
              payload={"username": user.username}, user=user)
    db.commit()
    return schemas.Token(access_token=token, user=user)


@router.get("/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(security.get_current_user)):
    return current_user
