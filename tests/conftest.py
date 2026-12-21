"""Test environment: throwaway SQLite DB, test-only JWT secret, mock LLM.

Env vars are set at conftest import time, before any test module imports
app.main, so the lazily-created engine picks up the test database.
"""

import os
import tempfile

_TMPDIR = tempfile.mkdtemp(prefix="fintrust-test-")

os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TMPDIR}/test.db")
os.environ.setdefault("JWT_SECRET", "test-only-secret-not-for-production")
os.environ.setdefault("LLM_MODE", "mock")
