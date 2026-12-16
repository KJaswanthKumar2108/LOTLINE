from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import Organisation, User
from app.schemas import LoginRequest, TokenResponse, UserOut
from app.services.audit import log_audit
from app.services.auth import create_access_token, get_current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _user_out(user: User, db: Session) -> UserOut:
    org = db.query(Organisation).filter(Organisation.id == user.organisation_id).first()
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "Read-only Viewer",
        organisation_id=user.organisation_id,
        organisation_name=org.name if org else "Unknown",
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower(), User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(user)
    log_audit(
        db,
        organisation_id=user.organisation_id,
        user_id=user.id,
        action="USER_LOGIN",
        entity_type="User",
        entity_id=user.id,
        details={"email": user.email, "role": user.role.name if user.role else ""},
        ip_address=request.client.host if request.client else "",
    )
    db.commit()
    return TokenResponse(access_token=token, user=_user_out(user, db))


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_audit(
        db,
        organisation_id=current_user.organisation_id,
        user_id=current_user.id,
        action="USER_LOGOUT",
        entity_type="User",
        entity_id=current_user.id,
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _user_out(current_user, db)
