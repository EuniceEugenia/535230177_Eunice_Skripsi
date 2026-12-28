"""
Authentication and security regression tests:
- Login / logout / session lifecycle
- SSRF allowlist validation on /api/kunjungan
- HMAC-SHA256 stateless session signing on Vercel serverless API
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend import main as local_api  # noqa: E402
from backend.test_helpers import configure_test_auth  # noqa: E402


def _load_vercel_module():
    vercel_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "api", "index.py")
    )
    spec = importlib.util.spec_from_file_location("vercel_api_security_test", vercel_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_auth():
    local_api.load_data()
    email, password = configure_test_auth(local_api)
    client = TestClient(local_api.app)

    # 1. Unauthenticated API access should fail
    resp = client.get("/api/members")
    assert resp.status_code == 401

    # 2. Login with wrong password
    resp = client.post("/api/auth/login", json={"email": email, "password": "wrong"})
    assert resp.status_code == 401

    # 3. Login with valid test password
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    assert "session_id" in client.cookies

    # 4. /api/auth/me
    resp = client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json()["email"] == email

    # 5. Access protected endpoint
    resp = client.get("/api/members")
    assert resp.status_code == 200

    # 6. Logout invalidates session on backend
    resp = client.post("/api/auth/logout")
    assert resp.status_code == 200
    resp = client.get("/api/members")
    assert resp.status_code == 401


def test_ssrf_protection_on_kunjungan_endpoint():
    local_api.load_data()
    email, password = configure_test_auth(local_api)
    client = TestClient(local_api.app)
    assert client.post("/api/auth/login", json={"email": email, "password": password}).status_code == 200

    # Allowlisted valid HTTPS Google Sheets URL passes validator
    assert local_api.validate_google_sheets_url(
        "https://docs.google.com/spreadsheets/d/1AbC_dEf-123456/edit#gid=0"
    )

    # Disallowed / SSRF target URLs must be rejected immediately without network fetch
    blocked_urls = [
        "http://127.0.0.1:8000/api/health",
        "http://localhost:8000/api/metadata",
        "http://169.254.169.254/latest/meta-data/",
        "https://evil.example.com/spreadsheets/d/12345/edit",
        "http://docs.google.com/spreadsheets/d/12345/edit",  # non-HTTPS
        "file:///etc/passwd",
    ]
    for bad_url in blocked_urls:
        assert not local_api.validate_google_sheets_url(bad_url), f"Should block {bad_url}"
        resp = client.get("/api/kunjungan", params={"sheet_url": bad_url})
        assert resp.status_code == 200
        body = resp.json()
        assert body["connected"] is False
        assert body["source"] == "error"
        assert "Google Sheets" in (body.get("error") or "")


def test_vercel_hmac_session_token_security():
    vercel_api = _load_vercel_module()
    vercel_api.load_data()
    email, password = configure_test_auth(vercel_api)

    client = TestClient(vercel_api.app)
    login_res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login_res.status_code == 200
    valid_cookie = client.cookies.get("session_id")
    assert valid_cookie == vercel_api.get_auth_token()

    # Legacy unsigned sha256(email + hash) cookie must NOT be accepted when SESSION_SECRET is set
    forged_legacy = hashlib.sha256((email + vercel_api.ADMIN_HASH).encode()).hexdigest()
    assert forged_legacy != valid_cookie

    forged_client = TestClient(vercel_api.app)
    forged_client.cookies.set("session_id", forged_legacy)
    assert forged_client.get("/api/auth/me").status_code == 401
    assert forged_client.get("/api/members").status_code == 401

    # Tampered cookie must be rejected
    forged_client.cookies.set("session_id", "0" * 64)
    assert forged_client.get("/api/auth/me").status_code == 401


def test_synced_sheet_alamat_override_on_member_detail():
    from frontend.api.shared import build_member_detail_response

    vercel_api = _load_vercel_module()
    vercel_api.load_data()
    row = vercel_api.DATA["df"][vercel_api.DATA["df"]["Nomor_str"] == "111"].iloc[0]

    # Without synced address, Vercel/public detail stays redacted
    res_default = build_member_detail_response(
        row=row,
        metrics=vercel_api.DATA["metrics"],
        kunjungan_info={"visited": False, "status_label": "Belum Dikunjungi", "alamat": None},
    )
    assert res_default["alamat"] == "Dirahasiakan (Privasi Jemaat)"

    # With synced Google Sheets address, detail resolves real address
    res_synced = build_member_detail_response(
        row=row,
        metrics=vercel_api.DATA["metrics"],
        kunjungan_info={
            "visited": False,
            "status_label": "Belum Dikunjungi",
            "alamat": "Jl. Contoh Sinkronisasi No. 111",
        },
    )
    assert res_synced["alamat"] == "Jl. Contoh Sinkronisasi No. 111"


if __name__ == "__main__":
    test_auth()
    test_ssrf_protection_on_kunjungan_endpoint()
    test_vercel_hmac_session_token_security()
    test_synced_sheet_alamat_override_on_member_detail()
    print("[PASS] All auth & security tests passed.")
