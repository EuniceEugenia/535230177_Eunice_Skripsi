import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from backend.main import app, load_data

def test_auth():
    print("Loading data...")
    load_data()
    
    client = TestClient(app)
    
    print("Testing Auth flow...")
    
    # 1. Unauthenticated API access should fail
    resp = client.get("/api/members")
    assert resp.status_code == 401
    print("[PASS] Unauthenticated API returns 401")
    
    # 2. Login with wrong password
    resp = client.post("/api/auth/login", json={"email": "admin@gkb-dashboard.local", "password": "wrong"})
    assert resp.status_code == 401
    print("[PASS] Login with wrong password returns 401")
    
    # 3. Login with correct password
    resp = client.post("/api/auth/login", json={"email": "admin@gkb-dashboard.local", "password": "GkbDashboard@2026!"})
    assert resp.status_code == 200
    assert "session_id" in client.cookies
    print("[PASS] Login successful, cookie set")
    
    # 4. /api/auth/me
    resp = client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@gkb-dashboard.local"
    print("[PASS] /api/auth/me returns centralized identity")
    
    # 5. Access protected endpoint
    resp = client.get("/api/members")
    assert resp.status_code == 200
    print("[PASS] Authenticated API access succeeds")

    # 6. Logout
    resp = client.post("/api/auth/logout")
    assert resp.status_code == 200
    
    # Check session invalidated on backend
    resp = client.get("/api/members")
    assert resp.status_code == 401
    print("[PASS] Logout invalidates session")

if __name__ == "__main__":
    test_auth()
