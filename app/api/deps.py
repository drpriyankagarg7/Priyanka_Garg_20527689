"""FastAPI dependencies: JWT authentication and role-based authorization.

401 for missing/invalid credentials, 403 for authenticated users without
the required role (AGENTS.md section 6).
"""

from __future__ import annotations

from typing import Callable

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.db import UserRow, get_db
from app.core.security import decode_token


def get_current_user(
    request: Request, session: Session = Depends(get_db)
) -> UserRow:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing or malformed authorization header",
        )
    token = auth.removeprefix("Bearer ").strip()
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or expired token",
        )
    user = session.query(UserRow).filter(UserRow.username == payload.get("sub")).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="unknown subject",
        )
    return user


def require_role(*roles: str) -> Callable:
    def checker(user: UserRow = Depends(get_current_user)) -> UserRow:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="insufficient role",
            )
        return user

    return checker
