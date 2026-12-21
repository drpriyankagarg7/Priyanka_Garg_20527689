"""POST /auth/login -- obtain a JWT for a synthetic seed user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core import audit
from app.core.db import UserRow, get_db
from app.core.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, session: Session = Depends(get_db)) -> TokenResponse:
    user = session.query(UserRow).filter(UserRow.username == body.username).first()
    if user is None or not verify_password(body.password, user.hashed_password):
        audit.write_event(
            session,
            actor=body.username,
            action="auth_login_failure",
        )
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid credentials",
        )
    audit.write_event(session, actor=user.username, action="auth_login_success")
    session.commit()
    token = create_access_token(
        subject=user.username, role=user.role, customer_id=user.customer_id
    )
    return TokenResponse(access_token=token)
