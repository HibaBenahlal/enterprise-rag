from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_name
from app.core.exceptions import ForbiddenError
from app.core.security import create_access_token, verify_password
from app.database.session import get_db
from app.models.models import User
from app.repositories.repositories import get_user_by_email
from app.schemas.schemas import LoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.hashed_password) or not user.is_active:
        raise ForbiddenError("Identifiants invalides.")
    token = create_access_token(user.id, role_name(user))
    return TokenResponse(
        access_token=token,
        user=UserOut(id=user.id, email=user.email, full_name=user.full_name, role=role_name(user)),
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut(id=user.id, email=user.email, full_name=user.full_name, role=role_name(user))
