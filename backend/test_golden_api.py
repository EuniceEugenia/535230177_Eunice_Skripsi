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
    
    expected = {
        "111": {"rf_prob": 0.0717, "rf_class": "Aman", "xgb_prob": 0.0995, "xgb_class": "Aman"},
        "144": {"rf_prob": 0.1072, "rf_class": "Aman", "xgb_prob": 0.3832, "xgb_class": "Aman"},
        "145": {"rf_prob": 0.5886, "rf_class": "Berisiko", "xgb_prob": 0.6827, "xgb_class": "Berisiko"},
    }
    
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
        
        print(f"  RF: {rf_prob:.4f} ({rf_class}) | Expected: {expected[gid]['rf_prob']} ({expected[gid]['rf_class']})")
        print(f"  XGB: {xgb_prob:.4f} ({xgb_class}) | Expected: {expected[gid]['xgb_prob']} ({expected[gid]['xgb_class']})")
        
        assert abs(rf_prob - expected[gid]["rf_prob"]) < 0.001
        assert rf_class == expected[gid]["rf_class"]
        assert abs(xgb_prob - expected[gid]["xgb_prob"]) < 0.001
        assert xgb_class == expected[gid]["xgb_class"]
        
        print(f"  SHAP Check...")
        shap_response = client.get(f"/api/members/{gid}/shap")
        assert shap_response.status_code == 200
        shap_data = shap_response.json()
        assert len(shap_data["features"]) > 0
        assert len(shap_data["random_forest_shap"]) == len(shap_data["features"])
        assert len(shap_data["xgboost_shap"]) == len(shap_data["features"])
        print(f"  [PASS]")

    print("\nALL GOLDEN TESTS PASSED.")

if __name__ == "__main__":
    run_tests()
