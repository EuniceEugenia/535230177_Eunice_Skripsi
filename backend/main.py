"""
GKB Attendance Risk Dashboard API (Local / Persistent Full-Feature Backend)
Supports centralized single-account authentication, dynamic metadata,
live 11-feature single-member prediction with TreeSHAP, and dataset
upload, validation, modular retraining with hot-reload, and 1-click rollback.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, datetime
import io
import json
import os
import secrets
import sys
import tempfile
import threading
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
import joblib
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
import pandas as pd
from pydantic import BaseModel, Field

load_dotenv()

# Ensure repository root is importable
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from frontend.api.shared import (  # noqa: E402
    build_member_detail_response,
    build_members_response,
    build_stats_response,
    clean_feature_name,
    clean_text_field,
    compute_global_shap_summary,
    fetch_kunjungan_data as _fetch_kunjungan_shared,
    load_json_optional,
    prepare_dashboard_dataframe,
    resolve_sheet_csv_url,
    safe_float,
    validate_google_sheets_url,
    verify_credentials as _verify_credentials_shared,
)
from src.analysis.feature_engineering import (  # noqa: E402
    FEATURE_SCHEMA,
    FEATURES,
    ID_COL,
    NON_INPUT_SCHEMA,
    TARGET,
    build_base_dataset_from_raw_files,
    clean_feature_label_id,
    generate_enhanced_features,
    generate_monthly_attendance_matrix,
    normalize_categorical_columns,
    validate_uploaded_dataframe,
)
from src.analysis.shap_utils import get_rf_explainer, get_xgb_explainer  # noqa: E402
from src.analysis.training_pipeline import (  # noqa: E402
    DEFAULT_PERIOD_METADATA,
    build_dataset_metadata,
    ensure_baseline_backup,
    list_backups,
    restore_backup_snapshot,
    run_full_retraining_pipeline,
)

# Re-export shared helpers for backward compatibility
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

# Artifact paths
DASHBOARD_DATA_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "dashboard_data.csv")
PUBLIC_DASHBOARD_DATA_PATH = os.path.join(BASE_DIR, "frontend", "outputs", "dashboard", "dashboard_data.csv")
SHAP_RF_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "shap_values_rf.pkl")
SHAP_XGB_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "shap_values_xgb.pkl")
FEATURE_NAMES_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "feature_names.pkl")
FEATURE_LABELS_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "feature_labels.json")
MODEL_METRICS_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "model_metrics.json")
DATASET_METADATA_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "dataset_metadata.json")
MODEL_HISTORY_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "model_history.json")
AUDIT_SUMMARY_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "label_and_imbalance_audit.json")
LOCAL_KUNJUNGAN_PATH = os.path.join(BASE_DIR, "outputs", "sheets", "kunjungan_tpw.csv")

PREPROCESSOR_PATH = os.path.join(BASE_DIR, "outputs", "models", "preprocessor.pkl")
RF_MODEL_PATH = os.path.join(BASE_DIR, "outputs", "models", "rf_final.pkl")
XGB_MODEL_PATH = os.path.join(BASE_DIR, "outputs", "models", "xgb_final.pkl")

# Auth Configuration (KISS Single Centralized GKB Account; configure via .env)
DEFAULT_HASH = "$2b$12$PV93Iq3bE7Ua3qseLS0jeuhdpIot/zBUG6Qw.qShgmSXEf11Lvu9S"
ADMIN_EMAIL = os.getenv("DASHBOARD_ADMIN_EMAIL", "admin@gkb-dashboard.local")
ADMIN_HASH = os.getenv("DASHBOARD_ADMIN_PASSWORD_HASH", DEFAULT_HASH)

ACTIVE_SESSIONS: dict[str, str] = {}
VALIDATION_CACHE: dict[str, dict[str, Any]] = {}
DATA_LOCK = threading.RLock()
DATA: dict[str, Any] = {}


def fetch_kunjungan_data(sheet_url: str | None = None) -> dict[str, Any]:
    """Fetch TPW pastoral visit status with SSRF allowlist & local CSV fallback."""
    return _fetch_kunjungan_shared(
        sheet_url=sheet_url,
        local_kunjungan_path=LOCAL_KUNJUNGAN_PATH,
    )


def load_data() -> None:
    """Load or hot-reload all dashboard data, SHAP matrices, models, and metadata thread-safely."""
    csv_path = DASHBOARD_DATA_PATH if os.path.exists(DASHBOARD_DATA_PATH) else PUBLIC_DASHBOARD_DATA_PATH
    if not os.path.exists(csv_path):
        raise RuntimeError("Dashboard data not found. Run pipeline first.")

    with open(MODEL_METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    kunjungan_paths = [
        LOCAL_KUNJUNGAN_PATH,
        os.path.join(BASE_DIR, "frontend", "public", "sheets", "kunjungan_tpw.csv"),
        os.path.join(BASE_DIR, "frontend", "outputs", "sheets", "kunjungan_tpw.csv"),
    ]
    df = prepare_dashboard_dataframe(pd.read_csv(csv_path), metrics, kunjungan_paths)

    shap_rf = joblib.load(SHAP_RF_PATH)
    shap_xgb = joblib.load(SHAP_XGB_PATH)
    feature_names = joblib.load(FEATURE_NAMES_PATH)
    features = list(feature_names)
    shap_global = compute_global_shap_summary(shap_rf, shap_xgb, features)

    metadata = load_json_optional(DATASET_METADATA_PATH)
    if metadata is None:
        metadata = build_dataset_metadata(
            df_dash=df,
            metrics_data=metrics,
            feature_names=features,
            period_metadata=DEFAULT_PERIOD_METADATA,
            source_filename="dataset_jemaat_final.csv (Baseline Skripsi)",
            label_source="rule_based_gkb",
        )
    history = load_json_optional(MODEL_HISTORY_PATH, default=[])
    audit_summary = load_json_optional(AUDIT_SUMMARY_PATH, default=None)
    feature_labels = load_json_optional(FEATURE_LABELS_PATH, default=None) or {
        f: clean_feature_label_id(f) for f in features
    }

    preprocessor = joblib.load(PREPROCESSOR_PATH) if os.path.isfile(PREPROCESSOR_PATH) else None
    rf_model = joblib.load(RF_MODEL_PATH) if os.path.isfile(RF_MODEL_PATH) else None
    xgb_model = joblib.load(XGB_MODEL_PATH) if os.path.isfile(XGB_MODEL_PATH) else None
    explainer_rf = get_rf_explainer(rf_model) if rf_model is not None else None
    explainer_xgb = get_xgb_explainer(xgb_model) if xgb_model is not None else None

    with DATA_LOCK:
        DATA["df"] = df
        DATA["metrics"] = metrics
        DATA["shap_rf"] = shap_rf
        DATA["shap_xgb"] = shap_xgb
        DATA["feature_names"] = feature_names
        DATA["feature_labels"] = feature_labels
        DATA["shap_global"] = shap_global
        DATA["metadata"] = metadata
        DATA["history"] = history
        DATA["audit_summary"] = audit_summary
        DATA["preprocessor"] = preprocessor
        DATA["rf_model"] = rf_model
        DATA["xgb_model"] = xgb_model
        DATA["explainer_rf"] = explainer_rf
        DATA["explainer_xgb"] = explainer_xgb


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


# --- AUTHENTICATION (Single Centralized Official GKB Account) ---
class LoginRequest(BaseModel):
    email: str
    password: str


def _verify_credentials(email: str, password: str) -> bool:
    """Return True if credentials match the centralized official GKB account."""
    return _verify_credentials_shared(email, password, ADMIN_EMAIL, ADMIN_HASH)


@app.post("/api/auth/login")
def login(req: LoginRequest, response: Response):
    if not _verify_credentials(req.email, req.password):
        raise HTTPException(status_code=401, detail="Email atau password salah.")

    session_id = secrets.token_hex(32)
    email_norm = req.email.strip().lower()
    ACTIVE_SESSIONS[session_id] = email_norm

    is_prod = bool(frontend_url)
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="none" if is_prod else "lax",
        secure=is_prod,
    )
    return {"authenticated": True, "email": email_norm}


@app.get("/api/auth/me")
def get_me(request: Request):
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"authenticated": True, "email": ACTIVE_SESSIONS[session_id]}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    session_id = request.cookies.get("session_id")
    if session_id in ACTIVE_SESSIONS:
        del ACTIVE_SESSIONS[session_id]
    response.delete_cookie("session_id")
    return {"message": "Logged out"}


def require_auth(request: Request) -> str:
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return ACTIVE_SESSIONS[session_id]


# --- CORE OPERATIONAL ENDPOINTS ---
@app.get("/api/health")
def health():
    with DATA_LOCK:
        pop = len(DATA.get("df", []))
        sel = DATA.get("metrics", {}).get("selected_model", "random_forest")
    return {"status": "ok", "population": pop, "selected_model": sel}


@app.get("/api/metadata")
def get_metadata(user: str = Depends(require_auth)):
    """Single Source of Truth for dynamic UI metrics, periods, 11-feature schema, and audit summary."""
    with DATA_LOCK:
        meta = dict(DATA.get("metadata", {}))
        metrics = DATA.get("metrics", {})
        audit = DATA.get("audit_summary")
    meta["selection_rationale"] = metrics.get("selection_rationale", {})
    meta["selected_model"] = metrics.get("selected_model", meta.get("selected_model", "random_forest"))
    meta["selected_model_label"] = (
        "Random Forest" if meta["selected_model"] == "random_forest" else "XGBoost"
    )
    meta["generated_at"] = metrics.get("generated_at", meta.get("generated_at"))
    meta["test_set_size"] = metrics.get("test_set_size", meta.get("dataset_summary", {}).get("test_size", 0))
    meta["audit_summary"] = audit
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

    with DATA_LOCK:
        df = DATA["df"].copy()
        selected_model = DATA.get("metrics", {}).get("selected_model", "random_forest")

    return build_members_response(
        df=df,
        selected_model=selected_model,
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
    with DATA_LOCK:
        df = DATA["df"]
        metrics = DATA["metrics"]
        jemaat = df[df["Nomor_str"] == nomor]
        if jemaat.empty:
            raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
        row = jemaat.iloc[0].copy()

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
    return build_member_detail_response(row=row, metrics=metrics, kunjungan_info=kunjungan_info)


@app.get("/api/members/{nomor}/shap")
def get_member_shap(nomor: str, user: str = Depends(require_auth)):
    with DATA_LOCK:
        df = DATA["df"]
        jemaat_idx_list = df.index[df["Nomor_str"] == nomor].tolist()
        if not jemaat_idx_list:
            raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
        jemaat_idx = jemaat_idx_list[0]
        shap_rf = DATA["shap_rf"]
        shap_xgb = DATA["shap_xgb"]
        feature_names = list(DATA["feature_names"])

    rf_contrib = shap_rf[jemaat_idx, :, 1] if len(shap_rf.shape) == 3 else shap_rf[jemaat_idx]
    xgb_contrib = shap_xgb[jemaat_idx]

    return {
        "nomor": nomor,
        "features": feature_names,
        "random_forest_shap": rf_contrib.tolist(),
        "xgboost_shap": xgb_contrib.tolist(),
    }


@app.get("/api/stats")
def get_stats(user: str = Depends(require_auth)):
    with DATA_LOCK:
        df = DATA["df"].copy()
    return build_stats_response(df)


@app.get("/api/models")
def get_models(user: str = Depends(require_auth)):
    with DATA_LOCK:
        return DATA.get("metrics", {}).get("models", {})


@app.get("/api/shap/global")
def get_global_shap(user: str = Depends(require_auth)):
    with DATA_LOCK:
        return DATA.get("shap_global", {"random_forest": [], "xgboost": []})


# --- LIVE 11-FEATURE SINGLE-MEMBER PREDICTION ---
class SinglePredictionRequest(BaseModel):
    Gender: str = Field(..., description="Jenis kelamin jemaat (Pria / Wanita / Unknown)")
    Wilayah: str = Field(..., description="Wilayah pelayanan (1-12, LK, Unknown)")
    Total_Hadir_2024: float = Field(..., ge=0, le=53)
    Total_Hadir_2025: float = Field(..., ge=0, le=53)
    Active_Months_2025: int = Field(..., ge=0, le=12)
    Variability_2025: float = Field(..., ge=0.0, le=15.0)
    Trend_H2_H1_2025: float = Field(..., ge=-52.0, le=52.0)
    Rasio_Hari_Raya: float = Field(..., ge=0.0, le=1.0)
    Total_Hadir_Komisi_2025: float = Field(..., ge=0.0, le=150.0)
    Jumlah_Anak_Aktif_2025: int = Field(..., ge=0, le=20)
    Anak_Berhenti: int = Field(..., ge=0, le=1)


@app.post("/api/predict/single")
def predict_single_member(
    req: SinglePredictionRequest,
    user: str = Depends(require_auth),
):
    """Run real-time inference & local TreeSHAP on 11 explicit member input attributes."""
    with DATA_LOCK:
        preprocessor = DATA.get("preprocessor")
        rf_model = DATA.get("rf_model")
        xgb_model = DATA.get("xgb_model")
        explainer_rf = DATA.get("explainer_rf")
        explainer_xgb = DATA.get("explainer_xgb")
        metrics = DATA.get("metrics", {})
        feature_labels = DATA.get("feature_labels", {})

    if preprocessor is None or rf_model is None or xgb_model is None:
        raise HTTPException(
            status_code=503,
            detail="Artefak model inferensi belum tersedia di server ini.",
        )

    raw_input = req.model_dump()
    df_in = pd.DataFrame([raw_input])[FEATURES]
    df_in = normalize_categorical_columns(df_in, keep_na_for_imputer=False)

    X_proc = preprocessor.transform(df_in)
    encoded_names = list(preprocessor.get_feature_names_out())

    rf_prob = float(rf_model.predict_proba(X_proc)[0, 1])
    xgb_prob = float(xgb_model.predict_proba(X_proc)[0, 1])
    rf_thresh = float(metrics["models"]["random_forest"]["threshold"])
    xgb_thresh = float(metrics["models"]["xgboost"]["threshold"])
    selected_model = metrics.get("selected_model", "random_forest")

    is_inactive = float(req.Total_Hadir_2025) == 0.0
    rf_class = "Tidak Aktif" if is_inactive else ("Berisiko" if rf_prob >= rf_thresh else "Aman")
    xgb_class = "Tidak Aktif" if is_inactive else ("Berisiko" if xgb_prob >= xgb_thresh else "Aman")

    shap_rf_raw = explainer_rf.shap_values(X_proc)
    if isinstance(shap_rf_raw, list):
        rf_vec = np.asarray(shap_rf_raw[1])[0]
    elif len(np.asarray(shap_rf_raw).shape) == 3:
        rf_vec = np.asarray(shap_rf_raw)[0, :, 1]
    else:
        rf_vec = np.asarray(shap_rf_raw)[0]

    xgb_vec = np.asarray(explainer_xgb.shap_values(X_proc))[0]

    def _format_shap_items(vec: np.ndarray) -> list[dict[str, Any]]:
        items = [
            {
                "feature": feat,
                "label": feature_labels.get(feat, clean_feature_label_id(feat)),
                "shap_value": round(float(val), 5),
                "direction": "meningkatkan_risiko" if float(val) >= 0 else "menurunkan_risiko",
            }
            for feat, val in zip(encoded_names, vec)
        ]
        items.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
        return items

    rf_shap_items = _format_shap_items(rf_vec)
    xgb_shap_items = _format_shap_items(xgb_vec)

    active_class = rf_class if selected_model == "random_forest" else xgb_class
    active_prob = rf_prob if selected_model == "random_forest" else xgb_prob
    active_thresh = rf_thresh if selected_model == "random_forest" else xgb_thresh

    if is_inactive:
        operational_note = (
            "Total Hadir Periode Dasar = 0 memicu aturan deterministik status 'Tidak Aktif' "
            "(arsip tidak aktif atau jemaat baru / cold-start yang belum memiliki riwayat periode dasar). "
            "Probabilitas operasional ditampilkan sebagai N/A agar tidak keliru dihitung mengalami penurunan >50%."
        )
    elif active_class == "Berisiko":
        operational_note = (
            f"Probabilitas risiko ({active_prob * 100:.2f}%) mencapai/melampaui ambang keputusan "
            f"({active_thresh * 100:.0f}%), sehingga direkomendasikan masuk daftar prioritas kunjungan TPW."
        )
    else:
        operational_note = (
            f"Probabilitas risiko ({active_prob * 100:.2f}%) berada di bawah ambang keputusan "
            f"({active_thresh * 100:.0f}%), sehingga pola kehadiran dinilai masih terjaga (Aman)."
        )

    return {
        "inputs_received": raw_input,
        "input_count": len(FEATURES),
        "is_inactive_override": is_inactive,
        "selected_model": selected_model,
        "selected_model_label": "Random Forest" if selected_model == "random_forest" else "XGBoost",
        "operational_status": active_class,
        "operational_note": operational_note,
        "predictions": {
            "random_forest": {
                "probability": None if is_inactive else round(rf_prob, 6),
                "raw_probability": round(rf_prob, 6),
                "class": rf_class,
                "threshold": rf_thresh,
            },
            "xgboost": {
                "probability": None if is_inactive else round(xgb_prob, 6),
                "raw_probability": round(xgb_prob, 6),
                "class": xgb_class,
                "threshold": xgb_thresh,
            },
        },
        "shap_local": {
            "random_forest": rf_shap_items[:10],
            "xgboost": xgb_shap_items[:10],
        },
    }


# --- DATA MANAGEMENT & RETRAINING ENDPOINTS ---
@app.get("/api/admin/status")
def get_admin_status(admin_email: str = Depends(require_auth)):
    """Return active model summary, dataset metadata, available backups, and retraining history."""
    ensure_baseline_backup(BASE_DIR)
    with DATA_LOCK:
        metrics = DATA.get("metrics", {})
        meta = DATA.get("metadata", {})
        history = DATA.get("history", [])
    return {
        "deployment_mode": "local_full",
        "can_retrain": True,
        "admin_email": admin_email,
        "selected_model": metrics.get("selected_model", "random_forest"),
        "selected_model_label": (
            "Random Forest"
            if metrics.get("selected_model", "random_forest") == "random_forest"
            else "XGBoost"
        ),
        "generated_at": metrics.get("generated_at"),
        "dataset_summary": meta.get("dataset_summary", {}),
        "periods": meta.get("periods", DEFAULT_PERIOD_METADATA),
        "source_filename": meta.get("source_filename", "dataset_jemaat_final.csv"),
        "label_source": meta.get("label_source", "rule_based_gkb"),
        "models": metrics.get("models", {}),
        "selection_rationale": metrics.get("selection_rationale", {}),
        "backups": list_backups(BASE_DIR),
        "history": history,
    }


@app.get("/api/admin/template")
def download_admin_dataset_template(
    format: str = "xlsx",
    user: str = Depends(require_auth),
):
    """Download structured 11-feature dataset upload template (.xlsx or .csv)."""
    cols = [ID_COL, "Alamat"] + FEATURES + ["Total_Hadir_2026", TARGET]
    sample_rows = [
        [9001, "Jl. Contoh Raya No. 1", "Wanita", "3", 6, 40, 12, 0.82, 2, 0.67, 5, 1, 0, 22, 0],
        [9002, "Jl. Contoh Raya No. 2", "Pria", "6", 4, 18, 8, 1.35, -8, 0.22, 0, 0, 0, 2, 1],
        [9003, "Jl. Contoh Raya No. 3", "Wanita", "4", 2, 12, 6, 1.10, -4, 0.33, 6, 2, 0, 3, 0],
        [9004, "Jl. Contoh Raya No. 4", "Pria", "LK", 5, 25, 10, 0.95, 1, 0.56, 0, 0, 1, 14, 0],
        [9005, "Jl. Contoh Raya No. 5", "Wanita", "11", 0, 0, 0, 0.0, 0, 0.0, 0, 0, 0, 0, 0],
    ]
    df_tmpl = pd.DataFrame(sample_rows, columns=cols)

    if format.lower() == "csv":
        buf = io.StringIO()
        df_tmpl.to_csv(buf, index=False)
        return StreamingResponse(
            io.BytesIO(buf.getvalue().encode("utf-8")),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="Template_Dataset_GKB_11Fitur.csv"'},
        )

    wb = Workbook()
    ws = wb.active
    ws.title = "Dataset_Upload"
    ws.append(cols)
    fill_h = PatternFill(start_color="5B21B6", end_color="5B21B6", fill_type="solid")
    font_h = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    for idx in range(1, len(cols) + 1):
        c = ws.cell(row=1, column=idx)
        c.fill = fill_h
        c.font = font_h
        c.alignment = Alignment(horizontal="center", vertical="center")
    for r in sample_rows:
        ws.append(r)
    ws.freeze_panes = "A2"

    ws2 = wb.create_sheet("Panduan_11_Atribut")
    guide_headers = ["Nama Kolom", "Peran", "Tipe", "Rentang Valid", "Alias Lintas Tahun", "Keterangan"]
    ws2.append(guide_headers)
    for idx in range(1, len(guide_headers) + 1):
        c = ws2.cell(row=1, column=idx)
        c.fill = fill_h
        c.font = font_h
    for spec in FEATURE_SCHEMA:
        ws2.append(
            [
                spec["key"],
                f"Input Model ({spec['group']})",
                spec["dtype"],
                spec["valid_range"],
                ", ".join(spec.get("aliases", [])),
                spec["description"],
            ]
        )
    for non in NON_INPUT_SCHEMA:
        ws2.append([non["key"], non["role"], "-", "Non-Input", "-", non["reason"]])

    out_buf = io.BytesIO()
    wb.save(out_buf)
    out_buf.seek(0)
    return StreamingResponse(
        out_buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="Template_Dataset_GKB_11Fitur.xlsx"'},
    )


def _read_uploaded_tabular(upload: UploadFile, content: bytes) -> pd.DataFrame:
    fname = (upload.filename or "").lower()
    if fname.endswith(".csv"):
        return pd.read_csv(io.BytesIO(content))
    if fname.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(content))
    raise HTTPException(
        status_code=400,
        detail="Format berkas tidak didukung. Unggah berkas berformat .csv atau .xlsx.",
    )


def _parse_optional_iso_date(raw_str: str | None) -> date | None:
    if raw_str is None:
        return None
    cleaned = str(raw_str).strip()
    if not cleaned:
        return None
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Format tanggal tidak valid ('{cleaned}'). Gunakan format YYYY-MM-DD (contoh: 2024-11-10).",
        ) from exc


@app.post("/api/admin/validate-dataset")
async def validate_admin_dataset(
    upload_mode: str = Form("structured"),
    label_mode: str = Form("auto"),
    weeks_base: int = Form(0),
    weeks_target: int = Form(0),
    drop_ratio: float = Form(0.5),
    start_prev_date: str | None = Form(None),
    cutoff_target_date: str | None = Form(None),
    file: UploadFile | None = File(None),
    file_prev: UploadFile | None = File(None),
    file_base: UploadFile | None = File(None),
    file_target: UploadFile | None = File(None),
    file_pw: UploadFile | None = File(None),
    file_usindah: UploadFile | None = File(None),
    files_anak_prev: list[UploadFile] = File(default=[]),
    files_anak_base: list[UploadFile] = File(default=[]),
    user: str = Depends(require_auth),
):
    """
    Validate an uploaded dataset (Mode 1: Structured CSV/XLSX OR Mode 2: Raw Gerejasoft
    multi-file XLSX exports) and return validation diagnostics + preview + token.
    """
    source_name = "uploaded_dataset"
    extra_warnings: list[str] = []
    parsed_start_prev = _parse_optional_iso_date(start_prev_date)
    parsed_cutoff_target = _parse_optional_iso_date(cutoff_target_date)

    try:
        if upload_mode == "raw_gerejasoft":
            if not (file_prev and file_base and file_target):
                raise HTTPException(
                    status_code=400,
                    detail="Mode Ekspor Mentah Gerejasoft memerlukan minimal 3 file Excel: Ibadah Umum Periode Awal, Periode Dasar, dan Periode Target.",
                )
            source_name = f"Gerejasoft Raw ({file_base.filename} -> {file_target.filename})"
            with tempfile.TemporaryDirectory() as tmpdir:
                def _save_tmp(uf: UploadFile | None, name: str) -> str | None:
                    if uf is None or not (uf.filename or "").strip():
                        return None
                    path = os.path.join(tmpdir, name)
                    with open(path, "wb") as f_out:
                        f_out.write(uf.file.read())
                    return path

                def _save_tmp_list(uploads: list[UploadFile], prefix: str) -> list[str]:
                    paths: list[str] = []
                    for idx, uf in enumerate(uploads or []):
                        if uf is None or not (uf.filename or "").strip():
                            continue
                        ext = os.path.splitext(uf.filename)[1].lower() or ".xlsx"
                        p = _save_tmp(uf, f"{prefix}_{idx:02d}{ext}")
                        if p:
                            paths.append(p)
                    return paths

                p_prev = _save_tmp(file_prev, "umum_prev.xlsx")
                p_base = _save_tmp(file_base, "umum_base.xlsx")
                p_target = _save_tmp(file_target, "umum_target.xlsx")
                p_pw = _save_tmp(file_pw, "pw.xlsx")
                p_us = _save_tmp(file_usindah, "usindah.xlsx")
                anak_prev_paths = _save_tmp_list(files_anak_prev, "anak_prev")
                anak_base_paths = _save_tmp_list(files_anak_base, "anak_base")

                df_base = build_base_dataset_from_raw_files(
                    file_prev=p_prev,
                    file_base=p_base,
                    file_target=p_target,
                    file_pw=p_pw,
                    file_usindah=p_us,
                    year_prev=None,
                    year_base=None,
                    year_target=None,
                    start_prev=parsed_start_prev,
                    cutoff_target=parsed_cutoff_target,
                    weeks_base=weeks_base if weeks_base > 0 else None,
                    weeks_target=weeks_target if weeks_target > 0 else None,
                    drop_ratio=drop_ratio,
                )
                df_raw = generate_enhanced_features(
                    df_base,
                    file_2025=p_base,
                    base_year=None,
                    file_pw=p_pw,
                    file_usindah=p_us,
                    anak_prev_files=anak_prev_paths,
                    anak_base_files=anak_base_paths,
                )

                try:
                    monthly_df = generate_monthly_attendance_matrix(
                        df_raw[ID_COL].tolist(),
                        file_2024=p_prev,
                        file_2025=p_base,
                        file_2026=p_target,
                        year_prev=None,
                        year_base=None,
                        year_target=None,
                        start_prev=parsed_start_prev,
                        cutoff_target=parsed_cutoff_target,
                    )
                    for col in monthly_df.columns:
                        df_raw[col] = df_raw[ID_COL].map(monthly_df[col]).fillna(0).astype(int)
                except Exception as m_exc:
                    extra_warnings.append(
                        f"Matriks tren bulanan tidak dapat diekstrak otomatis ({m_exc}); model tetap dapat dilatih normal."
                    )

                if not anak_prev_paths and not anak_base_paths:
                    extra_warnings.append(
                        "Berkas Anak/Remaja opsional tidak diunggah; fitur 'Jumlah_Anak_Aktif_2025' dan 'Anak_Berhenti' disetel ke 0."
                    )
                if parsed_start_prev is None and parsed_cutoff_target is None and weeks_base == 0 and weeks_target == 0:
                    extra_warnings.append(
                        "Mode Tanggal & Minggu Otomatis aktif: sistem menghitung seluruh kolom tanggal Minggu secara otomatis dari berkas ekspor Excel."
                    )
        else:
            if file is None:
                raise HTTPException(status_code=400, detail="Berkas dataset wajib diunggah.")
            source_name = file.filename or "uploaded_dataset.csv"
            content = await file.read()
            df_raw = _read_uploaded_tabular(file, content)
    except HTTPException:
        raise
    except Exception as exc:
        return {
            "valid": False,
            "errors": [f"Gagal membaca berkas unggahan: {exc}"],
            "warnings": [],
            "summary": {"total_rows": 0, "valid_rows": 0, "error_count": 1, "warning_count": 0},
            "preview": [],
            "validation_token": None,
        }

    eff_weeks_base = weeks_base if weeks_base > 0 else 52
    eff_weeks_target = weeks_target if weeks_target > 0 else 29
    result = validate_uploaded_dataframe(
        df_raw,
        label_mode=label_mode,
        weeks_base=eff_weeks_base,
        weeks_target=eff_weeks_target,
        drop_ratio=drop_ratio,
    )
    if extra_warnings:
        result["warnings"] = extra_warnings + result["warnings"]
        result["summary"]["warning_count"] = len(result["warnings"])

    validation_token = None
    if result["valid"] and result["cleaned_df"] is not None:
        validation_token = secrets.token_urlsafe(16)
        if len(VALIDATION_CACHE) >= 5:
            oldest_key = next(iter(VALIDATION_CACHE))
            del VALIDATION_CACHE[oldest_key]
        VALIDATION_CACHE[validation_token] = {
            "df": result["cleaned_df"],
            "source_filename": source_name,
            "label_source": result["summary"].get("label_source", "verified_column"),
        }

    return {
        "valid": result["valid"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "summary": result["summary"],
        "preview": result["preview"],
        "validation_token": validation_token,
        "source_filename": source_name,
    }


@app.post("/api/admin/retrain")
async def retrain_admin_models(
    validation_token: str | None = Form(None),
    label_mode: str = Form("auto"),
    feature_period_label: str = Form(DEFAULT_PERIOD_METADATA["feature_period_label"]),
    target_period_label: str = Form(DEFAULT_PERIOD_METADATA["target_period_label"]),
    prev_year_label: str = Form(DEFAULT_PERIOD_METADATA["prev_year_label"]),
    base_year_label: str = Form(DEFAULT_PERIOD_METADATA["base_year_label"]),
    target_year_label: str = Form(DEFAULT_PERIOD_METADATA["target_year_label"]),
    file: UploadFile | None = File(None),
    user: str = Depends(require_auth),
):
    """
    Execute full deterministic retraining of Random Forest & XGBoost on validated data,
    atomically swap artifacts, and hot-reload in-memory dashboard state.
    """
    df_to_train = None
    source_filename = "uploaded_dataset.csv"
    label_source = "verified_column"

    if validation_token and validation_token in VALIDATION_CACHE:
        cached = VALIDATION_CACHE.pop(validation_token)
        df_to_train = cached["df"]
        source_filename = cached["source_filename"]
        label_source = cached["label_source"]
    elif file is not None:
        content = await file.read()
        df_raw = _read_uploaded_tabular(file, content)
        val = validate_uploaded_dataframe(df_raw, label_mode=label_mode)
        if not val["valid"] or val["cleaned_df"] is None:
            raise HTTPException(
                status_code=400,
                detail="; ".join(val["errors"]) or "Dataset tidak lolos validasi.",
            )
        df_to_train = val["cleaned_df"]
        source_filename = file.filename or "uploaded_dataset.csv"
        label_source = val["summary"].get("label_source", "verified_column")
    else:
        raise HTTPException(
            status_code=400,
            detail="Harap lakukan validasi dataset terlebih dahulu (validation_token kedaluwarsa atau berkas belum dipilih).",
        )

    period_meta = {
        "feature_period_label": feature_period_label.strip() or DEFAULT_PERIOD_METADATA["feature_period_label"],
        "target_period_label": target_period_label.strip() or DEFAULT_PERIOD_METADATA["target_period_label"],
        "prev_year_label": prev_year_label.strip() or DEFAULT_PERIOD_METADATA["prev_year_label"],
        "base_year_label": base_year_label.strip() or DEFAULT_PERIOD_METADATA["base_year_label"],
        "target_year_label": target_year_label.strip() or DEFAULT_PERIOD_METADATA["target_year_label"],
    }

    try:
        report = run_full_retraining_pipeline(
            df_dataset=df_to_train,
            base_dir=BASE_DIR,
            period_metadata=period_meta,
            label_source=label_source,
            source_filename=source_filename,
            generate_beeswarm=True,
        )
        load_data()
        return report
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Pelatihan ulang model gagal: {exc}") from exc


class RollbackRequest(BaseModel):
    backup_id: str = "baseline_skripsi"


@app.post("/api/admin/rollback")
def rollback_admin_models(
    req: RollbackRequest,
    user: str = Depends(require_auth),
):
    """Restore model and dashboard artifacts from a backup snapshot (default: baseline_skripsi)."""
    try:
        result = restore_backup_snapshot(BASE_DIR, backup_id=req.backup_id)
        load_data()
        return {"status": "restored", **result}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal memulihkan snapshot: {exc}") from exc
