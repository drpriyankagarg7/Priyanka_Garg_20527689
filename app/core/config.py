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


def get_settings() -> Settings:
    return Settings(
        llm_mode=os.getenv("LLM_MODE", "mock"),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        jwt_secret=os.getenv("JWT_SECRET", ""),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./fintrust.db"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        jwt_expire_minutes=int(os.getenv("JWT_EXPIRE_MINUTES", "60")),
    )
