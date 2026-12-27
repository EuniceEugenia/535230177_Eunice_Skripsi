"""Shared synthetic authentication helpers for backend test suites (zero hardcoded secrets)."""

from __future__ import annotations

import bcrypt

TEST_ADMIN_EMAIL = "test-admin@gkb-dashboard.local"
TEST_ADMIN_PASSWORD = "Synthetic-Test-Password-Only!"
TEST_SESSION_SECRET = "synthetic-test-hmac-secret-key-0123456789abcdef"
_TEST_ADMIN_HASH = bcrypt.hashpw(
    TEST_ADMIN_PASSWORD.encode("utf-8"),
    bcrypt.gensalt(rounds=4),
).decode("utf-8")


def configure_test_auth(module) -> tuple[str, str]:
    """
    Point a FastAPI backend module (local or Vercel) to synthetic test-only
    credentials so tests run deterministically without any real password in Git.
    """
    module.ADMIN_EMAIL = TEST_ADMIN_EMAIL
    module.ADMIN_HASH = _TEST_ADMIN_HASH
    if hasattr(module, "SESSION_SECRET"):
        module.SESSION_SECRET = TEST_SESSION_SECRET
    if hasattr(module, "ACTIVE_SESSIONS"):
        module.ACTIVE_SESSIONS.clear()
    return TEST_ADMIN_EMAIL, TEST_ADMIN_PASSWORD
