import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from backend import main as local_api
from backend.test_helpers import configure_test_auth
from src.analysis.feature_engineering import REDACTED_ADDRESS_TEXT


def load_vercel_api_module():
    """Load the Vercel serverless FastAPI module (frontend/api/index.py)."""
    vercel_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "api", "index.py")
    )
    spec = importlib.util.spec_from_file_location("vercel_api_index", vercel_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_text_cleaner(label: str, module):
    """Verify clean_text_field normalizes NaN/empty/whitespace safely."""
    assert module.clean_text_field(None) == "Tidak Diketahui", f"[{label}] None failed"
    assert module.clean_text_field(float("nan")) == "Tidak Diketahui", f"[{label}] NaN failed"
    assert module.clean_text_field("") == "Tidak Diketahui", f"[{label}] Empty failed"
    assert module.clean_text_field("   ") == "Tidak Diketahui", f"[{label}] Blank failed"
    assert module.clean_text_field("  Pria  ") == "Pria", f"[{label}] Trim failed"


def verify_backend_instance(label: str, module):
    """Run full golden & integrity checks against a FastAPI backend module."""
    print(f"\n[{label}] Loading data...")
    module.load_data()
    email, password = configure_test_auth(module)
    verify_text_cleaner(label, module)

    client = TestClient(module.app)

    print(f"[{label}] Authenticating...")
    auth_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert auth_res.status_code == 200, f"[{label}] Login failed: {auth_res.text}"

    print(f"[{label}] Testing /api/health")
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["population"] == 935

    df_dash = module.DATA["df"]
    golden_ids = ["111", "144", "145"]
    sample_regression_ids = ["1057", "3855", "4395", "4257", "2065"]
    inactive_id = df_dash[df_dash["Total_Hadir_2025"] == 0].iloc[0]["Nomor_str"]

    golden_expected_classes = {
        "111": {"rf_class": "Aman", "xgb_class": "Aman"},
        "144": {"rf_class": "Aman", "xgb_class": "Aman"},
        "145": {"rf_class": "Berisiko", "xgb_class": "Berisiko"},
    }

    for gid in [*golden_ids, *sample_regression_ids, inactive_id]:
        response = client.get(f"/api/members/{gid}")
        assert response.status_code == 200, f"[{label}] Failed /api/members/{gid}"
        data = response.json()

        assert data["gender"] in ("Pria", "Wanita"), f"[{label}] Invalid detail gender for {gid}"
        assert data["alamat"] != "Tidak Diketahui" and len(data["alamat"].strip()) > 0

        preds = data["predictions"]
        rf_prob = preds["random_forest"]["probability"]
        rf_class = preds["random_forest"]["class"]
        xgb_prob = preds["xgboost"]["probability"]
        xgb_class = preds["xgboost"]["class"]

        if gid in golden_expected_classes:
            assert rf_class == golden_expected_classes[gid]["rf_class"]
            assert xgb_class == golden_expected_classes[gid]["xgb_class"]
        if gid == inactive_id:
            assert rf_class == "Tidak Aktif"
            assert xgb_class == "Tidak Aktif"

        row = df_dash[df_dash["Nomor_str"] == gid].iloc[0]
        assert abs(rf_prob - float(row["RF_Prob"])) < 1e-4
        assert abs(xgb_prob - float(row["XGB_Prob"])) < 1e-4

        # Verify monthly attendance payload
        assert "monthly_attendance" in data
        timeline = data["monthly_attendance"]["timeline"]
        assert len(timeline) == 21, f"Expected 21 months timeline, got {len(timeline)}"
        assert timeline[0]["label"] == "Nov 2024"
        assert timeline[-1]["label"] == "Jul 2026"
        assert "kunjungan" in data

        shap_response = client.get(f"/api/members/{gid}/shap")
        assert shap_response.status_code == 200
        shap_data = shap_response.json()
        assert len(shap_data["features"]) > 0
        assert len(shap_data["random_forest_shap"]) == len(shap_data["features"])
        assert len(shap_data["xgboost_shap"]) == len(shap_data["features"])

    print(f"[{label}] Testing /api/members directory payload...")
    members_res = client.get("/api/members")
    assert members_res.status_code == 200
    assert "no-store" in members_res.headers.get("Cache-Control", ""), (
        f"[{label}] Missing no-store Cache-Control header"
    )
    members_data = members_res.json()["members"]
    assert len(members_data) == 935, f"[{label}] Expected 935 members, got {len(members_data)}"
    assert [m["nomor"] for m in members_data[:5]] == ["3855", "1057", "4395", "4257", "2042"], (
        f"[{label}] Authoritative top 5 members mismatch: {[m['nomor'] for m in members_data[:5]]}"
    )
    assert [m["ranking"] for m in members_data[:5]] == [1, 2, 3, 4, 5], (
        f"[{label}] Authoritative top 5 rankings mismatch: {[m['ranking'] for m in members_data[:5]]}"
    )

    inactive_ids = set(df_dash[df_dash["Total_Hadir_2025"] == 0]["Nomor_str"].tolist())
    for m in members_data:
        assert "ranking" in m and isinstance(m["ranking"], int), f"[{label}] Missing/invalid ranking for {m['nomor']}"
        assert m["gender"] in ("Pria", "Wanita"), f"[{label}] Invalid gender for {m['nomor']}: {m.get('gender')}"
        assert m.get("alamat") != "Tidak Diketahui" and len(str(m.get("alamat", "")).strip()) > 0, (
            f"[{label}] Missing alamat for {m['nomor']}"
        )
        if m["nomor"] in inactive_ids:
            assert m["rf_class"] == "Tidak Aktif" and m["xgb_class"] == "Tidak Aktif"

    for gid in [*golden_ids, *sample_regression_ids]:
        api_m = next((m for m in members_data if m["nomor"] == gid), None)
        assert api_m is not None, f"[{label}] Member {gid} not found in /api/members"
        row = df_dash[df_dash["Nomor_str"] == gid].iloc[0]
        assert api_m["gender"] == row["Gender"]
        assert api_m["alamat"] == row["Alamat"]
        assert api_m["wilayah"] == str(row["Wilayah"])

    assert client.get("/api/stats").status_code == 200
    assert client.get("/api/models").status_code == 200
    assert client.get("/api/shap/global").status_code == 200
    kunjungan_res = client.get("/api/kunjungan")
    assert kunjungan_res.status_code == 200
    assert "visits" in kunjungan_res.json()

    print(f"[{label}] [PASS] All checks verified (Gender & Alamat populated for all 935 members).")
    return members_data


def verify_api_parity(local_members, vercel_members):
    """
    Ensure local FastAPI backend and Vercel serverless API return identical analytical
    payloads while enforcing public address redaction (`REDACTED_ADDRESS_TEXT`) on Vercel.
    """
    assert len(local_members) == len(vercel_members) == 935
    for ml, mv in zip(local_members, vercel_members):
        assert ml.keys() == mv.keys(), f"Schema mismatch: {ml.keys()} vs {mv.keys()}"
        for field in ("nomor", "ranking", "gender", "wilayah", "rf_class", "xgb_class"):
            assert ml[field] == mv[field], f"Field '{field}' mismatch for {ml['nomor']}: {ml[field]} vs {mv[field]}"
        assert mv["alamat"] == REDACTED_ADDRESS_TEXT, (
            f"Public/Vercel API must redact residential address for {mv['nomor']}, got: {mv['alamat']}"
        )
        assert math.isclose(ml["rf_probability"], mv["rf_probability"], rel_tol=1e-9)
        assert math.isclose(ml["xgb_probability"], mv["xgb_probability"], rel_tol=1e-9)
    print(
        "\n[PARITY & PRIVACY PASS] backend/main.py and frontend/api/index.py produce identical "
        "analytical payloads with residential addresses redacted on public/Vercel."
    )


def run_tests():
    vercel_api = load_vercel_api_module()
    local_members = verify_backend_instance("backend/main.py", local_api)
    vercel_members = verify_backend_instance("frontend/api/index.py", vercel_api)
    verify_api_parity(local_members, vercel_members)
    print("\nALL GOLDEN & PARITY TESTS PASSED.")


def test_golden():
    run_tests()


if __name__ == "__main__":
    run_tests()
