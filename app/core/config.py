"""Runtime configuration sourced from environment variables.

Secrets are never hard-coded; see .env.example. LLM_MODE defaults to the
deterministic offline "mock" mode required by AGENTS.md section 5.
"""

from __future__ import annotations

import os
from typing import NamedTuple

from dotenv import load_dotenv

load_dotenv()


class Settings(NamedTuple):
    llm_mode: str
    llm_api_key: str
    jwt_secret: str
    database_url: str
    jwt_algorithm: str
    jwt_expire_minutes: int


def _env(name: str, default: str = "") -> str:
    """Empty env values (e.g. a copied .env.example) fall back to default."""
    return os.getenv(name) or default


def get_settings() -> Settings:
    return Settings(
        llm_mode=_env("LLM_MODE", "mock"),
        llm_api_key=_env("LLM_API_KEY"),
        jwt_secret=_env("JWT_SECRET"),
        database_url=_env("DATABASE_URL", "sqlite:///./fintrust.db"),
        jwt_algorithm=_env("JWT_ALGORITHM", "HS256"),
        jwt_expire_minutes=int(_env("JWT_EXPIRE_MINUTES", "60")),
    )
