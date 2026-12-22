"""FastAPI dependencies: JWT authentication and role-based authorization.

401 for missing/invalid credentials, 403 for authenticated users without
the required role (AGENTS.md section 6).
"""

from __future__ import annotations

from typing import Callable, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import UserRow, get_db
from app.core.security import decode_token

# auto_error=False so missing/malformed credentials surface as 401
# (AGENTS.md section 6) rather than HTTPBearer's default 403; registering
# the scheme also makes Swagger /docs show the Authorize button.
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    session: Session = Depends(get_db),
) -> UserRow:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing or malformed authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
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
