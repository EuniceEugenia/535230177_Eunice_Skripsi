import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from backend.main import app, load_data

client = TestClient(app)

def run_tests():
    print("Loading data...")
    load_data()
    
    print("Authenticating...")
    client.post("/api/auth/login", json={"email": "admin@gkb-dashboard.local", "password": "GkbDashboard@2026!"})
    
    print("Testing /api/health")
    response = client.get("/api/health")
    assert response.status_code == 200
    print("Health check passed.")

    golden_ids = ["111", "144", "145"]
    
    golden_expected_classes = {
        "111": {"rf_class": "Aman", "xgb_class": "Aman"},
        "144": {"rf_class": "Aman", "xgb_class": "Aman"},
        "145": {"rf_class": "Berisiko", "xgb_class": "Berisiko"},
    }
    
    from backend.main import DATA
    df_dash = DATA['df']
    
    for gid in golden_ids:
        print(f"Testing ID {gid}")
        response = client.get(f"/api/members/{gid}")
        assert response.status_code == 200
        data = response.json()
        
        preds = data["predictions"]
        rf_prob = preds["random_forest"]["probability"]
        rf_class = preds["random_forest"]["class"]
        xgb_prob = preds["xgboost"]["probability"]
        xgb_class = preds["xgboost"]["class"]
        
        # Verify semantic class expectation for golden samples
        expected_rf_class = golden_expected_classes[gid]["rf_class"]
        expected_xgb_class = golden_expected_classes[gid]["xgb_class"]
        assert rf_class == expected_rf_class, f"ID {gid} RF class mismatch: {rf_class} vs {expected_rf_class}"
        assert xgb_class == expected_xgb_class, f"ID {gid} XGB class mismatch: {xgb_class} vs {expected_xgb_class}"
        
        # Verify exact numerical consistency with underlying dashboard artifact (Single Source of Truth)
        row = df_dash[df_dash['Nomor_str'] == gid].iloc[0]
        assert abs(rf_prob - float(row['RF_Prob'])) < 1e-4
        assert abs(xgb_prob - float(row['XGB_Prob'])) < 1e-4
        print(f"  RF: {rf_prob:.4f} ({rf_class}) | XGB: {xgb_prob:.4f} ({xgb_class}) [MATCHES CSV]")

        
        print(f"  SHAP Check...")
        shap_response = client.get(f"/api/members/{gid}/shap")
        assert shap_response.status_code == 200
        shap_data = shap_response.json()
        assert len(shap_data["features"]) > 0
        assert len(shap_data["random_forest_shap"]) == len(shap_data["features"])
        assert len(shap_data["xgboost_shap"]) == len(shap_data["features"])
        print(f"  [PASS]")

    print("Testing /api/members directory payload...")
    members_res = client.get("/api/members")
    assert members_res.status_code == 200
    assert "no-store" in members_res.headers.get("Cache-Control", "")
    members_data = members_res.json()["members"]
    assert len(members_data) == 935, f"Expected 935 members, got {len(members_data)}"

    # Check gender & alamat integrity for every member
    for m in members_data:
        assert m["gender"] in ("Pria", "Wanita"), f"Invalid gender for {m['nomor']}: {m['gender']}"
        assert m["alamat"] != "Tidak Diketahui" and len(m["alamat"].strip()) > 0, f"Missing alamat for {m['nomor']}"

    # Verify golden samples against underlying dataset
    for gid in golden_ids:
        api_m = next((m for m in members_data if m["nomor"] == gid), None)
        assert api_m is not None, f"Member {gid} not found in /api/members"
        row = df_dash[df_dash['Nomor_str'] == gid].iloc[0]
        assert api_m["gender"] == row["Gender"], f"Gender mismatch for {gid}: {api_m['gender']} vs {row['Gender']}"
        assert api_m["alamat"] == row["Alamat"], f"Alamat mismatch for {gid}: {api_m['alamat']} vs {row['Alamat']}"
    print("  [PASS] /api/members payload integrity verified (Gender & Alamat populated for all 935 members).")

    print("\nALL GOLDEN TESTS PASSED.")

def test_golden():
    run_tests()

if __name__ == "__main__":
    run_tests()
