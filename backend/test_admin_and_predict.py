"""
Automated test suite for Centralized Single-Account Auth, /api/metadata,
live 11-feature single-member prediction (/api/predict/single), Mode 2 Raw Gerejasoft
validation (Auto & Baseline Skripsi), and Admin Upload / Retrain / Hot-Reload / Rollback.
"""

from __future__ import annotations

import io
import os
import shutil
import sys

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend import main as local_api  # noqa: E402
from backend.test_helpers import configure_test_auth  # noqa: E402
from src.analysis.training_pipeline import (  # noqa: E402
    ensure_baseline_backup,
    restore_backup_snapshot,
)

_RAW_DIR = os.path.join(local_api.BASE_DIR, "dataset", "raw")
_HAS_RAW_GEREJASOFT = all(
    os.path.exists(os.path.join(_RAW_DIR, fname))
    for fname in (
        "Laporan 2024.xlsx",
        "Laporan 2025.xlsx",
        "Laporan 2026.xlsx",
        "Persekutuan Wanita 2025-2026.xlsx",
        "Persekutuan Usindah 2024-2026.xlsx",
    )
)


def _make_synthetic_csv(n_rows: int = 80, use_aliases: bool = False) -> bytes:
    rng = np.random.RandomState(42)
    rows = []
    for i in range(n_rows):
        is_risk = 1 if i < (n_rows // 4) else 0
        h25 = int(rng.randint(3, 18)) if is_risk else int(rng.randint(25, 50))
        rows.append(
            {
                "Nomor": 8000 + i,
                "Alamat": f"Jl. Contoh Uji No. {i + 1} Bogor",
                "Gender": "Pria" if i % 2 == 0 else "Wanita",
                "Wilayah": str((i % 12) + 1) if i % 7 != 0 else "LK",
                "Total_Hadir_2024": int(rng.randint(0, 8)),
                "Total_Hadir_2025": h25,
                "Active_Months_2025": min(12, max(1, h25 // 4)),
                "Variability_2025": round(float(rng.uniform(0.3, 1.8)), 2),
                "Trend_H2_H1_2025": int(rng.randint(-10, -1)) if is_risk else int(rng.randint(-1, 8)),
                "Rasio_Hari_Raya": round(float(rng.uniform(0.0, 0.9)), 2),
                "Total_Hadir_Komisi_2025": 0 if is_risk else int(rng.randint(0, 10)),
                "Jumlah_Anak_Aktif_2025": int(rng.randint(0, 3)),
                "Anak_Berhenti": 1 if (is_risk and i % 5 == 0) else 0,
                "Risiko_Turun": is_risk,
            }
        )
    df = pd.DataFrame(rows)
    if use_aliases:
        df = df.rename(
            columns={
                "Total_Hadir_2024": "Total_Hadir_Periode_Awal",
                "Total_Hadir_2025": "Total_Hadir_Periode_Dasar",
                "Active_Months_2025": "Active_Months",
                "Variability_2025": "Variability",
                "Trend_H2_H1_2025": "Trend_H2_H1",
                "Total_Hadir_Komisi_2025": "Total_Hadir_Komisi",
                "Jumlah_Anak_Aktif_2025": "Jumlah_Anak_Aktif",
            }
        )
        df["Sesi_Ibadah"] = "Sesi 1"  # Forbidden column should trigger warning & be ignored
    return df.to_csv(index=False).encode("utf-8")


def test_single_account_admin_access_protection():
    local_api.load_data()
    email, password = configure_test_auth(local_api)
    client = TestClient(local_api.app)

    # Unauthenticated requests to admin endpoints must be rejected (401)
    assert client.get("/api/admin/status").status_code == 401
    assert client.get("/api/admin/template").status_code == 401
    assert client.post("/api/admin/rollback", json={"backup_id": "baseline_skripsi"}).status_code == 401

    # Non-configured email must be rejected (401)
    res_bad = client.post(
        "/api/auth/login",
        json={"email": "majelis@gkb-dashboard.local", "password": password},
    )
    assert res_bad.status_code == 401

    # Login with centralized official GKB account
    res_admin = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert res_admin.status_code == 200
    assert res_admin.json()["email"] == email

    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email

    status_res = client.get("/api/admin/status")
    assert status_res.status_code == 200
    assert status_res.json()["can_retrain"] is True
    assert status_res.json()["deployment_mode"] == "local_full"


@pytest.mark.skipif(
    not _HAS_RAW_GEREJASOFT,
    reason="Raw Gerejasoft Excel files are gitignored for congregation privacy.",
)
def test_mode2_raw_gerejasoft_auto_and_baseline_validation():
    raw_dir = _RAW_DIR
    p_24 = os.path.join(raw_dir, "Laporan 2024.xlsx")
    p_25 = os.path.join(raw_dir, "Laporan 2025.xlsx")
    p_26 = os.path.join(raw_dir, "Laporan 2026.xlsx")
    p_pw = os.path.join(raw_dir, "Persekutuan Wanita 2025-2026.xlsx")
    p_us = os.path.join(raw_dir, "Persekutuan Usindah 2024-2026.xlsx")

    local_api.load_data()
    email, password = configure_test_auth(local_api)
    client = TestClient(local_api.app)
    client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )

    def _raw_files_payload():
        return [
            ("file_prev", ("Laporan 2024.xlsx", open(p_24, "rb").read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
            ("file_base", ("Laporan 2025.xlsx", open(p_25, "rb").read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
            ("file_target", ("Laporan 2026.xlsx", open(p_26, "rb").read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
            ("file_pw", ("Persekutuan Wanita 2025-2026.xlsx", open(p_pw, "rb").read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
            ("file_usindah", ("Persekutuan Usindah 2024-2026.xlsx", open(p_us, "rb").read(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
        ]

    # A) Default Auto Mode (no manual dates / weeks)
    res_auto = client.post(
        "/api/admin/validate-dataset",
        data={"upload_mode": "raw_gerejasoft", "label_mode": "auto", "weeks_base": "0", "weeks_target": "0", "drop_ratio": "0.5"},
        files=_raw_files_payload(),
    )
    assert res_auto.status_code == 200
    d_auto = res_auto.json()
    assert d_auto["valid"] is True
    assert d_auto["summary"]["total_rows"] == 935
    assert any("Otomatis" in w for w in d_auto["warnings"])
    assert any("cold-start" in w for w in d_auto["warnings"])

    # B) Baseline Skripsi Replication Mode (10 Nov 2024 - 19 Jul 2026)
    res_base = client.post(
        "/api/admin/validate-dataset",
        data={
            "upload_mode": "raw_gerejasoft",
            "label_mode": "auto",
            "weeks_base": "52",
            "weeks_target": "29",
            "drop_ratio": "0.5",
            "start_prev_date": "2024-11-10",
            "cutoff_target_date": "2026-07-19",
        },
        files=_raw_files_payload(),
    )
    assert res_base.status_code == 200
    d_base = res_base.json()
    assert d_base["valid"] is True
    assert d_base["summary"]["total_rows"] == 935
    assert d_base["summary"]["class_distribution"] == {"0": 753, "1": 182}
    assert d_base["summary"]["inactive_count"] == 127
    assert d_base["summary"]["cold_start_count"] == 47
    tok = d_base["validation_token"]
    assert tok in local_api.VALIDATION_CACHE
    cached_cols = set(local_api.VALIDATION_CACHE[tok]["df"].columns)
    assert "M_2024_11" in cached_cols and "M_2025_01" in cached_cols and "M_2026_07" in cached_cols


def test_metadata_and_single_prediction_simulator():
    local_api.load_data()
    email, password = configure_test_auth(local_api)
    client = TestClient(local_api.app)
    client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )

    # Verify /api/metadata single source of truth
    meta_res = client.get("/api/metadata")
    assert meta_res.status_code == 200
    meta = meta_res.json()
    assert len(meta["feature_schema"]) == 11
    assert len(meta["non_input_schema"]) == 4
    assert meta["dataset_summary"]["total_members"] == 935
    assert meta["audit_summary"] is not None
    assert meta["audit_summary"]["label_alignment"]["berisiko_count"] == 182

    # SIM-01: High-risk drastic drop
    sim01 = {
        "Gender": "Pria",
        "Wilayah": "3",
        "Total_Hadir_2024": 4,
        "Total_Hadir_2025": 12,
        "Active_Months_2025": 5,
        "Variability_2025": 1.45,
        "Trend_H2_H1_2025": -10,
        "Rasio_Hari_Raya": 0.11,
        "Total_Hadir_Komisi_2025": 0,
        "Jumlah_Anak_Aktif_2025": 0,
        "Anak_Berhenti": 0,
    }
    r1 = client.post("/api/predict/single", json=sim01)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["input_count"] == 11
    assert d1["is_inactive_override"] is False
    assert d1["operational_status"] == "Berisiko"
    assert len(d1["shap_local"]["random_forest"]) == 10
    assert len(d1["shap_local"]["xgboost"]) == 10

    # SIM-02: Consistent active -> Aman
    sim02 = {
        "Gender": "Wanita",
        "Wilayah": "6",
        "Total_Hadir_2024": 6,
        "Total_Hadir_2025": 42,
        "Active_Months_2025": 12,
        "Variability_2025": 0.65,
        "Trend_H2_H1_2025": 2,
        "Rasio_Hari_Raya": 0.78,
        "Total_Hadir_Komisi_2025": 6,
        "Jumlah_Anak_Aktif_2025": 1,
        "Anak_Berhenti": 0,
    }
    r2 = client.post("/api/predict/single", json=sim02)
    assert r2.status_code == 200
    assert r2.json()["operational_status"] == "Aman"

    # SIM-06: Inactive 2025 (0 attendance) -> Deterministic Tidak Aktif
    sim06 = {
        "Gender": "Wanita",
        "Wilayah": "1",
        "Total_Hadir_2024": 0,
        "Total_Hadir_2025": 0,
        "Active_Months_2025": 0,
        "Variability_2025": 0.0,
        "Trend_H2_H1_2025": 0,
        "Rasio_Hari_Raya": 0.0,
        "Total_Hadir_Komisi_2025": 0,
        "Jumlah_Anak_Aktif_2025": 0,
        "Anak_Berhenti": 0,
    }
    r6 = client.post("/api/predict/single", json=sim06)
    assert r6.status_code == 200
    d6 = r6.json()
    assert d6["is_inactive_override"] is True
    assert d6["operational_status"] == "Tidak Aktif"
    assert d6["predictions"]["random_forest"]["probability"] is None

    # Invalid payload (negative count / out of range Rasio_Hari_Raya) -> 422
    bad_payload = {**sim01, "Rasio_Hari_Raya": 1.8, "Active_Months_2025": -2}
    r_bad = client.post("/api/predict/single", json=bad_payload)
    assert r_bad.status_code == 422


def test_admin_template_validation_retrain_and_rollback():
    ensure_baseline_backup(local_api.BASE_DIR)
    local_api.load_data()
    email, password = configure_test_auth(local_api)
    client = TestClient(local_api.app)
    client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )

    # 1. Template download (.csv & .xlsx)
    t_csv = client.get("/api/admin/template?format=csv")
    assert t_csv.status_code == 200
    assert "Total_Hadir_Komisi_2025" in t_csv.text

    t_xlsx = client.get("/api/admin/template?format=xlsx")
    assert t_xlsx.status_code == 200
    assert len(t_xlsx.content) > 1000

    # 2. Invalid upload (missing required column)
    bad_csv = b"Nomor,Gender,Wilayah,Total_Hadir_2025,Risiko_Turun\n1,Pria,1,10,0\n"
    val_bad = client.post(
        "/api/admin/validate-dataset",
        data={"upload_mode": "structured", "label_mode": "auto"},
        files={"file": ("bad.csv", io.BytesIO(bad_csv), "text/csv")},
    )
    assert val_bad.status_code == 200
    assert val_bad.json()["valid"] is False
    assert len(val_bad.json()["errors"]) >= 1

    # 3. Valid upload with year-agnostic rolling-window aliases + forbidden column warning
    good_csv = _make_synthetic_csv(n_rows=80, use_aliases=True)
    val_ok = client.post(
        "/api/admin/validate-dataset",
        data={"upload_mode": "structured", "label_mode": "verified"},
        files={"file": ("rolling_2026_2027.csv", io.BytesIO(good_csv), "text/csv")},
    )
    assert val_ok.status_code == 200
    v_data = val_ok.json()
    assert v_data["valid"] is True
    assert v_data["summary"]["total_rows"] == 80
    assert len(v_data["summary"]["mapped_aliases"]) >= 5
    assert v_data["validation_token"] is not None

    created_backup_id = None
    try:
        # 4. End-to-end Retrain + Hot-Reload
        retrain_res = client.post(
            "/api/admin/retrain",
            data={
                "validation_token": v_data["validation_token"],
                "feature_period_label": "2025 & 2026",
                "target_period_label": "Jan – Jul 2027 (Uji Rolling Window)",
            },
        )
        assert retrain_res.status_code == 200, retrain_res.text
        rep = retrain_res.json()
        assert rep["status"] == "success"
        assert rep["after"]["population"] == 80
        created_backup_id = rep["backup_id"]

        # Verify hot-reload reflected immediately across API without server restart
        assert client.get("/api/health").json()["population"] == 80
        assert client.get("/api/metadata").json()["periods"]["target_period_label"] == "Jan – Jul 2027 (Uji Rolling Window)"

        # 5. Rollback to thesis baseline
        rb_res = client.post("/api/admin/rollback", json={"backup_id": "baseline_skripsi"})
        assert rb_res.status_code == 200
        assert rb_res.json()["population"] == 935
        assert client.get("/api/health").json()["population"] == 935
        models_after = client.get("/api/models").json()
        assert abs(models_after["random_forest"]["f1_score"] - 0.6061) < 1e-3
        assert abs(models_after["xgboost"]["f1_score"] - 0.6019) < 1e-3
    finally:
        # Guarantee baseline restored and remove test-created transient backup & history entries
        restore_backup_snapshot(local_api.BASE_DIR, "baseline_skripsi")
        if created_backup_id:
            bpath = os.path.join(local_api.BASE_DIR, "outputs", "backups", created_backup_id)
            if os.path.isdir(bpath):
                shutil.rmtree(bpath, ignore_errors=True)
        # Keep model_history clean after automated test
        for hpath in (
            os.path.join(local_api.BASE_DIR, "outputs", "dashboard", "model_history.json"),
            os.path.join(local_api.BASE_DIR, "frontend", "outputs", "dashboard", "model_history.json"),
        ):
            if os.path.isfile(hpath):
                with open(hpath, "w", encoding="utf-8") as f:
                    f.write("[]")
        local_api.load_data()


def test_vercel_serverless_preset_simulations():
    """Verify Vercel serverless API serves real pre-computed SIM-01..SIM-06 outputs and verified GKB status."""
    import importlib.util

    vercel_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "api", "index.py")
    )
    spec = importlib.util.spec_from_file_location("vercel_api_sim_test", vercel_path)
    vercel_api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vercel_api)
    vercel_api.load_data()
    email, password = configure_test_auth(vercel_api)

    client = TestClient(vercel_api.app)
    login_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200

    # Verify GKB confirmation badge status is verified (9 Des 2026)
    meta = client.get("/api/metadata").json()
    assert meta["audit_summary"]["expert_verification"]["status"] == "verified"

    # SIM-01 exact Tabel 4.5 match -> HTTP 200 on Vercel Serverless
    sim01 = {
        "Gender": "Pria",
        "Wilayah": "3",
        "Total_Hadir_2024": 6,
        "Total_Hadir_2025": 14,
        "Active_Months_2025": 5,
        "Variability_2025": 1.45,
        "Trend_H2_H1_2025": -10,
        "Rasio_Hari_Raya": 0.22,
        "Total_Hadir_Komisi_2025": 0,
        "Jumlah_Anak_Aktif_2025": 0,
        "Anak_Berhenti": 0,
    }
    r1 = client.post("/api/predict/single", json=sim01)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["is_precomputed_serverless"] is True
    assert d1["preset_id"] == "SIM-01"
    assert d1["operational_status"] == "Berisiko"
    assert abs(d1["predictions"]["random_forest"]["probability"] - 0.6138) < 1e-3
    assert abs(d1["predictions"]["xgboost"]["probability"] - 0.6903) < 1e-3
    assert len(d1["shap_local"]["random_forest"]) == 10

    # SIM-06 inactive override -> HTTP 200 on Vercel Serverless
    sim06 = {
        "Gender": "Wanita",
        "Wilayah": "4",
        "Total_Hadir_2024": 2,
        "Total_Hadir_2025": 0,
        "Active_Months_2025": 0,
        "Variability_2025": 0.0,
        "Trend_H2_H1_2025": 0,
        "Rasio_Hari_Raya": 0.0,
        "Total_Hadir_Komisi_2025": 0,
        "Jumlah_Anak_Aktif_2025": 0,
        "Anak_Berhenti": 0,
    }
    r6 = client.post("/api/predict/single", json=sim06)
    assert r6.status_code == 200
    assert r6.json()["operational_status"] == "Tidak Aktif"

    # Arbitrary custom input -> polite HTTP 501 guidance on Vercel Serverless
    custom = {**sim01, "Total_Hadir_2025": 19}
    rc = client.post("/api/predict/single", json=custom)
    assert rc.status_code == 501
    assert "SIM-01" in rc.json()["detail"]
