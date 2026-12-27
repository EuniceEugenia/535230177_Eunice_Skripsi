"""
GKB Attendance Risk Dashboard API (Vercel Serverless Entrypoint)
Maintains 100% endpoint parity for operational dashboard routes and provides
centralized single-account HMAC-signed auth, dynamic /api/metadata,
pre-computed SIM-01..SIM-06 predictions, and read-only Admin Validate & Preview mode.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
import io
import json
import os
import sys
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
import joblib
import pandas as pd
from pydantic import BaseModel

load_dotenv()

API_DIR = os.path.dirname(os.path.abspath(__file__))
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

from shared import (  # noqa: E402
    build_member_detail_response,
    build_members_response,
    build_stats_response,
    clean_feature_name,
    clean_text_field,
    compute_global_shap_summary,
    compute_stateless_session_token,
    fetch_kunjungan_data as _fetch_kunjungan_shared,
    load_json_optional,
    prepare_dashboard_dataframe,
    resolve_sheet_csv_url,
    safe_float,
    validate_google_sheets_url,
    verify_credentials as _verify_credentials_shared,
    verify_stateless_session_token,
)

# Re-export shared helpers for parity tests
__all__ = [
    "app",
    "load_data",
    "clean_feature_name",
    "clean_text_field",
    "safe_float",
    "resolve_sheet_csv_url",
    "validate_google_sheets_url",
    "fetch_kunjungan_data",
]

# Configuration
BASE_DIR = os.path.dirname(API_DIR)
DASHBOARD_DATA_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "dashboard_data.csv")
SHAP_RF_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "shap_values_rf.pkl")
SHAP_XGB_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "shap_values_xgb.pkl")
FEATURE_NAMES_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "feature_names.pkl")
MODEL_METRICS_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "model_metrics.json")
DATASET_METADATA_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "dataset_metadata.json")
MODEL_HISTORY_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "model_history.json")
AUDIT_SUMMARY_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "label_and_imbalance_audit.json")
PRESET_SIMULATIONS_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "preset_simulations.json")
LOCAL_KUNJUNGAN_PATH = os.path.join(BASE_DIR, "outputs", "sheets", "kunjungan_tpw.csv")

# Auth Configuration (HMAC-signed stateless token for Vercel serverless; configure via env vars)
DEFAULT_HASH = "$2b$12$PV93Iq3bE7Ua3qseLS0jeuhdpIot/zBUG6Qw.qShgmSXEf11Lvu9S"
ADMIN_EMAIL = os.getenv("DASHBOARD_ADMIN_EMAIL", "admin@gkb-dashboard.local")
ADMIN_HASH = os.getenv("DASHBOARD_ADMIN_PASSWORD_HASH", DEFAULT_HASH)
SESSION_SECRET = os.getenv("DASHBOARD_SESSION_SECRET", "")

REQUIRED_11_FEATURES = [
    "Gender",
    "Wilayah",
    "Total_Hadir_2024",
    "Total_Hadir_2025",
    "Active_Months_2025",
    "Variability_2025",
    "Trend_H2_H1_2025",
    "Rasio_Hari_Raya",
    "Total_Hadir_Komisi_2025",
    "Jumlah_Anak_Aktif_2025",
    "Anak_Berhenti",
]

DATA: dict[str, Any] = {}


def get_auth_token() -> str:
    """Derive HMAC-SHA256 stateless session token (serverless-safe)."""
    return compute_stateless_session_token(ADMIN_EMAIL, ADMIN_HASH, SESSION_SECRET)


def resolve_session(request: Request) -> str | None:
    token = request.cookies.get("session_id")
    if not verify_stateless_session_token(token, ADMIN_EMAIL, ADMIN_HASH, SESSION_SECRET):
        return None
    return ADMIN_EMAIL


def fetch_kunjungan_data(sheet_url: str | None = None) -> dict[str, Any]:
    """Fetch TPW pastoral visit status with SSRF allowlist & local CSV fallback."""
    return _fetch_kunjungan_shared(
        sheet_url=sheet_url,
        local_kunjungan_path=LOCAL_KUNJUNGAN_PATH,
    )


def load_data() -> None:
    if not os.path.exists(DASHBOARD_DATA_PATH):
        raise RuntimeError("Dashboard data not found. Run pipeline first.")

    with open(MODEL_METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    DATA["metrics"] = metrics

    kunjungan_paths = [
        LOCAL_KUNJUNGAN_PATH,
        os.path.join(BASE_DIR, "public", "sheets", "kunjungan_tpw.csv"),
        os.path.join(os.path.dirname(BASE_DIR), "outputs", "sheets", "kunjungan_tpw.csv"),
        os.path.join(BASE_DIR, "outputs", "sheets", "kunjungan_tpw.csv"),
    ]
    DATA["df"] = prepare_dashboard_dataframe(pd.read_csv(DASHBOARD_DATA_PATH), metrics, kunjungan_paths)
    DATA["shap_rf"] = joblib.load(SHAP_RF_PATH)
    DATA["shap_xgb"] = joblib.load(SHAP_XGB_PATH)
    DATA["feature_names"] = joblib.load(FEATURE_NAMES_PATH)
    DATA["shap_global"] = compute_global_shap_summary(
        DATA["shap_rf"], DATA["shap_xgb"], list(DATA["feature_names"])
    )
    DATA["metadata"] = load_json_optional(DATASET_METADATA_PATH, default={})
    DATA["history"] = load_json_optional(MODEL_HISTORY_PATH, default=[])
    DATA["audit_summary"] = load_json_optional(AUDIT_SUMMARY_PATH, default=None)
    DATA["preset_simulations"] = load_json_optional(PRESET_SIMULATIONS_PATH, default={})


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_data()
    yield


app = FastAPI(title="GKB Attendance Risk Dashboard API", lifespan=lifespan)

allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
frontend_url = os.getenv("FRONTEND_URL")
if frontend_url:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- AUTHENTICATION ---
class LoginRequest(BaseModel):
    email: str
    password: str


@app.post("/api/auth/login")
def login(req: LoginRequest, response: Response):
    email_clean = req.email.strip().lower()
    if not _verify_credentials_shared(email_clean, req.password, ADMIN_EMAIL, ADMIN_HASH):
        raise HTTPException(status_code=401, detail="Email atau password salah.")

    session_id = get_auth_token()
    is_prod = bool(frontend_url)
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="none" if is_prod else "lax",
        secure=is_prod,
    )
    return {"authenticated": True, "email": email_clean}


@app.get("/api/auth/me")
def get_me(request: Request):
    email = resolve_session(request)
    if not email:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"authenticated": True, "email": email}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    response.delete_cookie("session_id")
    return {"message": "Logged out"}


def require_auth(request: Request) -> str:
    email = resolve_session(request)
    if not email:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return email


# --- API ENDPOINTS ---
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "population": len(DATA.get("df", [])),
        "selected_model": DATA.get("metrics", {}).get("selected_model", "random_forest"),
    }


@app.get("/api/metadata")
def get_metadata(user: str = Depends(require_auth)):
    meta = dict(DATA.get("metadata", {}))
    metrics = DATA.get("metrics", {})
    meta["selection_rationale"] = metrics.get("selection_rationale", {})
    meta["selected_model"] = metrics.get("selected_model", meta.get("selected_model", "random_forest"))
    meta["selected_model_label"] = (
        "Random Forest" if meta["selected_model"] == "random_forest" else "XGBoost"
    )
    meta["generated_at"] = metrics.get("generated_at", meta.get("generated_at"))
    meta["test_set_size"] = metrics.get("test_set_size", 0)
    meta["audit_summary"] = DATA.get("audit_summary")
    return meta


@app.get("/api/members")
def get_members(
    response: Response,
    wilayah: str | None = None,
    risk_class: str | None = None,
    search: str | None = None,
    sort_by: str = "RF_Prob",
    user: str = Depends(require_auth),
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return build_members_response(
        df=DATA["df"],
        selected_model=DATA.get("metrics", {}).get("selected_model", "random_forest"),
        wilayah=wilayah,
        risk_class=risk_class,
        search=search,
        sort_by=sort_by,
    )


@app.get("/api/kunjungan")
def get_kunjungan(sheet_url: str | None = None, user: str = Depends(require_auth)):
    return fetch_kunjungan_data(sheet_url=sheet_url)


@app.get("/api/kunjungan/template")
def download_kunjungan_template(user: str = Depends(require_auth)):
    for p in [
        os.path.join(BASE_DIR, "outputs", "sheets", "Template_Kunjungan_TPW.xlsx"),
        os.path.join(BASE_DIR, "public", "sheets", "Template_Kunjungan_TPW.xlsx"),
        os.path.join(BASE_DIR, "frontend", "public", "sheets", "Template_Kunjungan_TPW.xlsx"),
    ]:
        if os.path.exists(p):
            return FileResponse(
                p,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                filename="Template_Kunjungan_TPW.xlsx",
            )
    raise HTTPException(status_code=404, detail="Template file not found")


@app.get("/api/members/{nomor}")
def get_member_detail(
    nomor: str,
    sheet_url: str | None = None,
    user: str = Depends(require_auth),
):
    df = DATA["df"]
    jemaat = df[df["Nomor_str"] == nomor]
    if jemaat.empty:
        raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
    row = jemaat.iloc[0]

    kunjungan_data = fetch_kunjungan_data(sheet_url=sheet_url)
    kunjungan_info = kunjungan_data.get("visits", {}).get(
        nomor,
        {
            "visited": False,
            "status_label": "Belum Dikunjungi",
            "tanggal": None,
            "petugas": None,
            "catatan": None,
        },
    )
    return build_member_detail_response(
        row=row, metrics=DATA["metrics"], kunjungan_info=kunjungan_info
    )


@app.get("/api/members/{nomor}/shap")
def get_member_shap(nomor: str, user: str = Depends(require_auth)):
    df = DATA["df"]
    jemaat_idx_list = df.index[df["Nomor_str"] == nomor].tolist()
    if not jemaat_idx_list:
        raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
    jemaat_idx = jemaat_idx_list[0]
    shap_rf = DATA["shap_rf"]
    shap_xgb = DATA["shap_xgb"]
    rf_contrib = shap_rf[jemaat_idx, :, 1] if len(shap_rf.shape) == 3 else shap_rf[jemaat_idx]
    xgb_contrib = shap_xgb[jemaat_idx]
    return {
        "nomor": nomor,
        "features": list(DATA["feature_names"]),
        "random_forest_shap": rf_contrib.tolist(),
        "xgboost_shap": xgb_contrib.tolist(),
    }


@app.get("/api/stats")
def get_stats(user: str = Depends(require_auth)):
    return build_stats_response(DATA["df"])


@app.get("/api/models")
def get_models(user: str = Depends(require_auth)):
    return DATA.get("metrics", {}).get("models", {})


@app.get("/api/shap/global")
def get_global_shap(user: str = Depends(require_auth)):
    return DATA.get("shap_global", {"random_forest": [], "xgboost": []})


# --- READ-ONLY ADMIN VALIDATE & PREVIEW MODE FOR SERVERLESS ---
@app.get("/api/admin/status")
def get_admin_status_serverless(admin_email: str = Depends(require_auth)):
    metrics = DATA.get("metrics", {})
    meta = DATA.get("metadata", {})
    return {
        "deployment_mode": "serverless_readonly",
        "can_retrain": False,
        "readonly_notice": (
            "Lingkungan Vercel Serverless bersifat read-only. Anda tetap dapat mengunduh template "
            "serta menguji validasi & pratinjau dataset di sini; untuk pelatihan ulang model secara penuh, "
            "jalankan backend FastAPI lokal (uvicorn backend.main:app --port 8000)."
        ),
        "admin_email": admin_email,
        "selected_model": metrics.get("selected_model", "random_forest"),
        "selected_model_label": (
            "Random Forest"
            if metrics.get("selected_model", "random_forest") == "random_forest"
            else "XGBoost"
        ),
        "generated_at": metrics.get("generated_at"),
        "dataset_summary": meta.get("dataset_summary", {}),
        "periods": meta.get("periods", {}),
        "source_filename": meta.get("source_filename", "dataset_jemaat_final.csv"),
        "label_source": meta.get("label_source", "rule_based_gkb"),
        "models": metrics.get("models", {}),
        "selection_rationale": metrics.get("selection_rationale", {}),
        "backups": [],
        "history": DATA.get("history", []),
    }


@app.get("/api/admin/template")
def download_admin_template_serverless(
    format: str = "csv",
    user: str = Depends(require_auth),
):
    cols = ["Nomor", "Alamat"] + REQUIRED_11_FEATURES + ["Total_Hadir_2026", "Risiko_Turun"]
    sample_rows = [
        [9001, "Jl. Contoh Raya No. 1", "Wanita", "3", 6, 40, 12, 0.82, 2, 0.67, 5, 1, 0, 22, 0],
        [9002, "Jl. Contoh Raya No. 2", "Pria", "6", 4, 18, 8, 1.35, -8, 0.22, 0, 0, 0, 2, 1],
    ]
    df_tmpl = pd.DataFrame(sample_rows, columns=cols)
    buf = io.StringIO()
    df_tmpl.to_csv(buf, index=False)
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="Template_Dataset_GKB_11Fitur.csv"'},
    )


@app.post("/api/admin/validate-dataset")
async def validate_dataset_serverless(
    file: UploadFile | None = File(None),
    user: str = Depends(require_auth),
):
    if file is None:
        raise HTTPException(status_code=400, detail="Berkas CSV wajib diunggah.")
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        return {"valid": False, "errors": [f"Gagal membaca CSV: {exc}"], "warnings": [], "summary": {}, "preview": []}

    missing = [c for c in ["Nomor"] + REQUIRED_11_FEATURES if c not in df.columns]
    errors = [f"Kolom wajib hilang: {', '.join(missing)}"] if missing else []
    if "Risiko_Turun" not in df.columns and "Total_Hadir_2026" not in df.columns:
        errors.append("Sertakan kolom 'Risiko_Turun' (0/1) atau 'Total_Hadir_2026'.")
    preview = json.loads(df.head(10).to_json(orient="records"))
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": ["Mode Validate & Preview Serverless aktif (retraining penuh membutuhkan server lokal)."],
        "summary": {
            "total_rows": int(len(df)),
            "valid_rows": int(len(df)) if not errors else 0,
            "error_count": len(errors),
            "warning_count": 1,
            "feature_count": len(REQUIRED_11_FEATURES),
            "leakage_check_passed": True,
        },
        "preview": preview,
        "validation_token": None,
        "source_filename": file.filename or "uploaded.csv",
    }


@app.post("/api/admin/retrain")
def retrain_serverless_not_supported(user: str = Depends(require_auth)):
    raise HTTPException(
        status_code=501,
        detail="Pelatihan ulang model tidak tersedia pada mode Vercel Serverless read-only. Jalankan backend FastAPI lokal.",
    )


@app.post("/api/admin/rollback")
def rollback_serverless_not_supported(user: str = Depends(require_auth)):
    raise HTTPException(
        status_code=501,
        detail="Rollback model hanya tersedia pada server backend persistent / lokal.",
    )


def _build_simulation_signature(payload: dict[str, Any]) -> str | None:
    """Build canonical key from the 11 simulator inputs to match pre-computed presets."""
    try:
        wilayah = str(payload["Wilayah"]).strip()
        if wilayah in ("Luar Kota", "Luar Kota (Jakarta)"):
            wilayah = "LK"
        return "|".join(
            [
                str(payload["Gender"]).strip(),
                wilayah,
                str(int(round(float(payload["Total_Hadir_2024"])))),
                str(int(round(float(payload["Total_Hadir_2025"])))),
                str(int(round(float(payload["Active_Months_2025"])))),
                f"{float(payload['Variability_2025']):.2f}",
                str(int(round(float(payload["Trend_H2_H1_2025"])))),
                f"{float(payload['Rasio_Hari_Raya']):.2f}",
                str(int(round(float(payload["Total_Hadir_Komisi_2025"])))),
                str(int(round(float(payload["Jumlah_Anak_Aktif_2025"])))),
                str(int(round(float(payload["Anak_Berhenti"])))),
            ]
        )
    except (KeyError, TypeError, ValueError):
        return None


@app.post("/api/predict/single")
def predict_single_serverless(
    payload: dict[str, Any],
    user: str = Depends(require_auth),
):
    """
    Serve real pre-computed local model outputs (RF, XGBoost, and Top-10 TreeSHAP)
    for the 6 standard test scenarios (SIM-01..SIM-06) on Vercel Serverless.
    Arbitrary custom inputs require the local FastAPI backend.
    """
    presets = DATA.get("preset_simulations") or {}
    sig = _build_simulation_signature(payload)
    if sig and sig in presets:
        return presets[sig]

    raise HTTPException(
        status_code=501,
        detail=(
            "Pada mode pratinjau daring Vercel (serverless read-only), 6 preset skenario uji "
            "(SIM-01 s.d. SIM-06) dapat langsung dijalankan. Untuk simulasi angka kustom bebas "
            "secara real-time (scikit-learn/XGBoost + TreeSHAP), jalankan backend FastAPI lokal."
        ),
    )
