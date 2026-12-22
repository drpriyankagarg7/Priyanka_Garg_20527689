"""Password hashing and JWT helpers.

Roles are fixed by AGENTS.md section 6: customer, analyst, admin.
"""

from __future__ import annotations

import secrets as _secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

ROLE_CUSTOMER = "customer"
ROLE_ANALYST = "analyst"
ROLE_ADMIN = "admin"
ROLES = {ROLE_CUSTOMER, ROLE_ANALYST, ROLE_ADMIN}

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# When JWT_SECRET is unset (e.g. a copied .env.example), a random per-process
# secret keeps local runs working. It is never persisted; tokens are only
# valid for the life of the process. Set JWT_SECRET for anything real.
_ephemeral_secret: Optional[str] = None


def _effective_secret() -> str:
    global _ephemeral_secret
    secret = get_settings().jwt_secret
    if secret:
        return secret
    if _ephemeral_secret is None:
        _ephemeral_secret = _secrets.token_hex(32)
        print("WARNING: JWT_SECRET not set; using an ephemeral dev secret")
    return _ephemeral_secret


def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


def create_access_token(
    subject: str,
    role: str,
    customer_id: Optional[str] = None,
    expires_minutes: Optional[int] = None,
) -> str:
    settings = get_settings()
    secret = _effective_secret()
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=expires_minutes or settings.jwt_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if customer_id:
        payload["customer_id"] = customer_id
    return jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(
        token,
        _effective_secret(),
        algorithms=[settings.jwt_algorithm],
    )
