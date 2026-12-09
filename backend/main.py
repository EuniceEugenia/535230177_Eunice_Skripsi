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
import math
import os
import re
import secrets
import ssl
import sys
import tempfile
import threading
from typing import Any
import urllib.request

import bcrypt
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

# Auth Configuration (KISS Single Centralized GKB Account, zero heavy DB)
DEFAULT_HASH = "$2b$12$PV93Iq3bE7Ua3qseLS0jeuhdpIot/zBUG6Qw.qShgmSXEf11Lvu9S"
ADMIN_EMAIL = os.getenv("DASHBOARD_ADMIN_EMAIL", "admin@gkb-dashboard.local")
ADMIN_HASH = os.getenv("DASHBOARD_ADMIN_PASSWORD_HASH", DEFAULT_HASH)

ACTIVE_SESSIONS: dict[str, str] = {}
VALIDATION_CACHE: dict[str, dict[str, Any]] = {}
DATA_LOCK = threading.RLock()
DATA: dict[str, Any] = {}


def clean_feature_name(name: str) -> str:
    """Clean encoded feature name for Global SHAP API backward compatibility."""
    cleaned = name
    if cleaned.startswith("numerical__"):
        cleaned = cleaned[len("numerical__") :]
    elif cleaned.startswith("categorical__"):
        cleaned = cleaned[len("categorical__") :]
    return cleaned.replace("_", " ")


def clean_text_field(val: Any, default: str = "Tidak Diketahui") -> str:
    """Safely normalize potentially missing text fields."""
    if pd.isna(val):
        return default
    cleaned = str(val).strip()
    return cleaned if cleaned else default


def _load_json_optional(path: str, default: Any = None) -> Any:
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def load_data() -> None:
    """Load or hot-reload all dashboard data, SHAP matrices, models, and metadata thread-safely."""
    csv_path = DASHBOARD_DATA_PATH if os.path.exists(DASHBOARD_DATA_PATH) else PUBLIC_DASHBOARD_DATA_PATH
    if not os.path.exists(csv_path):
        raise RuntimeError("Dashboard data not found. Run pipeline first.")

    df = pd.read_csv(csv_path)
    df["Wilayah"] = df["Wilayah"].fillna("Unknown").astype(str)
    df["Wilayah"] = df["Wilayah"].replace({"LK": "Luar Kota", "Luar Kota (Jakarta)": "Luar Kota"})

    with open(MODEL_METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    selected_model = metrics.get("selected_model", "random_forest")
    rf_thresh = float(metrics["models"]["random_forest"]["threshold"])
    xgb_thresh = float(metrics["models"]["xgboost"]["threshold"])

    df["RF_Risk_Label"] = df["RF_Prob"].apply(lambda x: "Berisiko" if x >= rf_thresh else "Aman")
    df["XGB_Risk_Label"] = df["XGB_Prob"].apply(lambda x: "Berisiko" if x >= xgb_thresh else "Aman")

    # Authoritative assignment for inactive members (Total_Hadir_2025 == 0)
    inactive_mask = df["Total_Hadir_2025"] == 0
    df.loc[inactive_mask, "RF_Risk_Label"] = "Tidak Aktif"
    df.loc[inactive_mask, "XGB_Risk_Label"] = "Tidak Aktif"
    df["Nomor_str"] = df["Nomor"].astype(str)

    # Authoritative ranking mapping from kunjungan_tpw.csv (only if population matches)
    rank_map: dict[str, int] = {}
    kunjungan_paths = [
        LOCAL_KUNJUNGAN_PATH,
        os.path.join(BASE_DIR, "frontend", "public", "sheets", "kunjungan_tpw.csv"),
        os.path.join(BASE_DIR, "frontend", "outputs", "sheets", "kunjungan_tpw.csv"),
    ]
    df_ids_set = set(df["Nomor_str"].tolist())
    for kp in kunjungan_paths:
        if os.path.exists(kp):
            try:
                df_ranks = pd.read_csv(kp, usecols=["Nomor", "Peringkat"])
                k_ids = set(df_ranks["Nomor"].astype(str).tolist())
                if k_ids == df_ids_set:
                    rank_map = dict(
                        zip(df_ranks["Nomor"].astype(str), df_ranks["Peringkat"].astype(int))
                    )
                    break
            except Exception:
                pass

    if rank_map:
        df["Peringkat"] = df["Nomor_str"].map(rank_map).fillna(len(df) + 1).astype(int)
    else:
        prob_col = "RF_Prob" if selected_model == "random_forest" else "XGB_Prob"
        df_tmp = df.copy()
        df_tmp["_inactive"] = (df_tmp["Total_Hadir_2025"] == 0).astype(int)
        df_tmp["_num_id"] = pd.to_numeric(df_tmp["Nomor"], errors="coerce").fillna(999999)
        df_tmp = df_tmp.sort_values(
            by=["_inactive", prob_col, "_num_id"], ascending=[True, False, True]
        )
        dyn_ranks = {n: idx + 1 for idx, n in enumerate(df_tmp["Nomor_str"].tolist())}
        df["Peringkat"] = df["Nomor_str"].map(dyn_ranks).astype(int)

    shap_rf = joblib.load(SHAP_RF_PATH)
    shap_xgb = joblib.load(SHAP_XGB_PATH)
    feature_names = joblib.load(FEATURE_NAMES_PATH)

    rf_matrix = shap_rf[:, :, 1] if len(shap_rf.shape) == 3 else shap_rf
    xgb_matrix = shap_xgb

    rf_mean = np.abs(rf_matrix).mean(axis=0)
    xgb_mean = np.abs(xgb_matrix).mean(axis=0)
    features = list(feature_names)

    rf_items = sorted(
        [
            {
                "feature": feat,
                "name": clean_feature_name(feat),
                "mean_abs_shap": round(float(val), 6),
            }
            for feat, val in zip(features, rf_mean)
        ],
        key=lambda x: x["mean_abs_shap"],
        reverse=True,
    )
    xgb_items = sorted(
        [
            {
                "feature": feat,
                "name": clean_feature_name(feat),
                "mean_abs_shap": round(float(val), 6),
            }
            for feat, val in zip(features, xgb_mean)
        ],
        key=lambda x: x["mean_abs_shap"],
        reverse=True,
    )

    # Load dynamic metadata, history, audit summary, and live inference models
    metadata = _load_json_optional(DATASET_METADATA_PATH)
    if metadata is None:
        metadata = build_dataset_metadata(
            df_dash=df,
            metrics_data=metrics,
            feature_names=features,
            period_metadata=DEFAULT_PERIOD_METADATA,
            source_filename="dataset_jemaat_final.csv (Baseline Skripsi)",
            label_source="rule_based_gkb",
        )
    history = _load_json_optional(MODEL_HISTORY_PATH, default=[])
    audit_summary = _load_json_optional(AUDIT_SUMMARY_PATH, default=None)
    feature_labels = _load_json_optional(FEATURE_LABELS_PATH, default=None) or {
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
        DATA["shap_global"] = {"random_forest": rf_items, "xgboost": xgb_items}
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


def safe_float(val: Any) -> float | None:
    if pd.isna(val) or math.isnan(val):
        return None
    return float(val)


# --- AUTHENTICATION (Single Centralized Official GKB Account) ---
class LoginRequest(BaseModel):
    email: str
    password: str


def _verify_credentials(email: str, password: str) -> bool:
    """Return True if credentials match the centralized official GKB account."""
    if email.strip().lower() != ADMIN_EMAIL.strip().lower():
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), ADMIN_HASH.encode("utf-8"))
    except Exception:
        return False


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

    active_prob_col = "RF_Prob" if selected_model == "random_forest" else "XGB_Prob"
    effective_sort = active_prob_col if sort_by == "active" else sort_by

    if wilayah:
        df = df[df["Wilayah"] == wilayah]
    if risk_class:
        if effective_sort == "RF_Prob":
            df = df[df["RF_Risk_Label"] == risk_class]
        else:
            df = df[df["XGB_Risk_Label"] == risk_class]
    if search:
        df = df[df["Nomor_str"].str.contains(search)]

    if effective_sort == active_prob_col:
        df = df.sort_values(by="Peringkat", ascending=True)
    elif effective_sort in df.columns:
        df = df.sort_values(by=effective_sort, ascending=False)
    else:
        df = df.sort_values(by="Peringkat", ascending=True)

    results = []
    for _, row in df.iterrows():
        results.append(
            {
                "nomor": row["Nomor_str"],
                "ranking": int(row["Peringkat"]) if pd.notna(row.get("Peringkat")) else 9999,
                "gender": clean_text_field(row.get("Gender")),
                "wilayah": row["Wilayah"],
                "alamat": clean_text_field(row.get("Alamat")),
                "rf_probability": safe_float(row["RF_Prob"]),
                "rf_class": row["RF_Risk_Label"],
                "xgb_probability": safe_float(row["XGB_Prob"]),
                "xgb_class": row["XGB_Risk_Label"],
            }
        )
    return {"members": results, "total": len(results)}


def resolve_sheet_csv_url(raw_url: str | None):
    """Convert Google Sheets view/edit link into CSV export URLs."""
    if not raw_url or not str(raw_url).strip():
        return None, None, None
    raw_url = str(raw_url).strip()

    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", raw_url)
    if match:
        sheet_id = match.group(1)
        gid_match = re.search(r"[#&?]gid=([0-9]+)", raw_url)
        gid = gid_match.group(1) if gid_match else "0"
        gviz_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&gid={gid}"
        export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        view_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
        return gviz_url, export_url, view_url

    if "export?format=csv" in raw_url or "gviz/tq" in raw_url or raw_url.endswith(".csv"):
        return raw_url, raw_url, raw_url

    return raw_url, raw_url, raw_url


def fetch_kunjungan_data(sheet_url: str | None = None):
    """Fetch TPW pastoral visit status from Google Sheets or local CSV fallback."""
    csv_text = None
    source = "none"
    effective_url = (
        sheet_url or os.getenv("KUNJUNGAN_SHEET_VIEW_URL") or os.getenv("KUNJUNGAN_SHEET_CSV_URL")
    )
    gviz_url, export_url, sheet_view_url = resolve_sheet_csv_url(effective_url)
    fetch_error = None

    if gviz_url:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/csv,text/plain,*/*",
            "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
        }
        for target_endpoint in [gviz_url, export_url]:
            if not target_endpoint:
                continue
            try:
                req = urllib.request.Request(target_endpoint, headers=headers)
                with urllib.request.urlopen(req, timeout=5, context=ssl_ctx) as resp:
                    raw_content = resp.read().decode("utf-8")
                    if raw_content and not raw_content.strip().startswith(("<!DOCTYPE", "<html")):
                        csv_text = raw_content
                        source = "google_sheets"
                        fetch_error = None
                        break
                    fetch_error = (
                        "Akses Google Sheets memerlukan login. Pastikan hak akses disetel "
                        "'Siapa saja yang memiliki link dapat melihat/mengedit'."
                    )
            except Exception as e:
                fetch_error = str(e)

    if csv_text is None and os.path.exists(LOCAL_KUNJUNGAN_PATH):
        try:
            with open(LOCAL_KUNJUNGAN_PATH, "r", encoding="utf-8") as f:
                csv_text = f.read()
                source = "local_file"
        except Exception:
            pass

    if not csv_text:
        return {
            "connected": False,
            "source": "none",
            "sheet_view_url": sheet_view_url or effective_url,
            "error": fetch_error or "Tidak ada data kunjungan yang tersedia.",
            "visits": {},
            "total_recorded": 0,
            "total_visited": 0,
        }

    try:
        sheet_df = pd.read_csv(io.StringIO(csv_text))
        sheet_df.columns = [
            str(c).strip().lower().replace("\r", "").replace("\n", "").replace(" ", "_").replace("-", "_")
            for c in sheet_df.columns
        ]
        nomor_col = next((c for c in sheet_df.columns if "nomor" in c or c == "id"), None)
        status_col = next(
            (c for c in sheet_df.columns if ("status" in c and "prioritas" not in c) or "kunjungan" in c),
            None,
        )
        tgl_col = next((c for c in sheet_df.columns if "tanggal" in c or "tgl" in c or "date" in c), None)
        petugas_col = next((c for c in sheet_df.columns if "petugas" in c or "tpw" in c or "oleh" in c), None)
        catatan_col = next((c for c in sheet_df.columns if "catatan" in c or "note" in c or "pastoral" in c), None)

        if not nomor_col:
            return {
                "connected": False,
                "source": "error",
                "error": "Kolom 'Nomor' jemaat tidak ditemukan pada spreadsheet.",
                "sheet_view_url": sheet_view_url or effective_url,
                "visits": {},
                "total_recorded": 0,
                "total_visited": 0,
            }

        visits = {}
        for _, r in sheet_df.iterrows():
            nomor_val = str(r.get(nomor_col, "")).strip()
            if not nomor_val or nomor_val.lower() == "nan":
                continue
            if nomor_val.endswith(".0"):
                nomor_val = nomor_val[:-2]

            status_raw = str(r.get(status_col, "")).strip().lower() if status_col else ""
            is_visited = "sudah" in status_raw or status_raw in ["ya", "yes", "done", "selesai", "1", "true"]
            tgl_raw = str(r.get(tgl_col, "")).strip() if tgl_col else ""
            petugas_raw = str(r.get(petugas_col, "")).strip() if petugas_col else ""
            catatan_raw = str(r.get(catatan_col, "")).strip() if catatan_col else ""

            visits[nomor_val] = {
                "visited": is_visited,
                "status_label": "Sudah Dikunjungi" if is_visited else "Belum Dikunjungi",
                "tanggal": tgl_raw if tgl_raw and tgl_raw.lower() != "nan" else None,
                "petugas": petugas_raw if petugas_raw and petugas_raw.lower() != "nan" else None,
                "catatan": catatan_raw if catatan_raw and catatan_raw.lower() != "nan" else None,
            }

        total_visited = sum(1 for v in visits.values() if v["visited"])
        return {
            "connected": True,
            "source": source,
            "sheet_view_url": sheet_view_url or effective_url,
            "error": fetch_error,
            "visits": visits,
            "total_recorded": len(visits),
            "total_visited": total_visited,
        }
    except Exception as e:
        return {
            "connected": False,
            "source": "error",
            "error": str(e),
            "sheet_view_url": sheet_view_url or effective_url,
            "visits": {},
            "total_recorded": 0,
            "total_visited": 0,
        }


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

    month_names_id = {
        1: "Jan",
        2: "Feb",
        3: "Mar",
        4: "Apr",
        5: "Mei",
        6: "Jun",
        7: "Jul",
        8: "Agu",
        9: "Sep",
        10: "Okt",
        11: "Nov",
        12: "Des",
    }

    monthly_cols = sorted(
        [
            (int(m.group(1)), int(m.group(2)), col)
            for col in row.index
            for m in [re.match(r"^M_(\d{4})_(\d{2})$", str(col))]
            if m
        ]
    )
    has_monthly = len(monthly_cols) > 0
    timeline = []
    latest_year = max((y for y, _, _ in monthly_cols), default=2026)
    if has_monthly:
        for yr, mo, col in monthly_cols:
            val = int(row.get(col, 0)) if pd.notna(row.get(col)) else 0
            timeline.append(
                {
                    "key": f"{yr}-{mo:02d}",
                    "year": yr,
                    "month": mo,
                    "label": f"{month_names_id.get(mo, str(mo))} {yr}",
                    "count": val,
                    "period": "observasi" if yr == latest_year else "fitur",
                }
            )

    total_fitur = float(row.get("Total_Hadir_2024", 0)) + float(row.get("Total_Hadir_2025", 0))
    total_observasi_2026 = sum(item["count"] for item in timeline if item["period"] == "observasi")

    monthly_attendance = {
        "has_timeline": has_monthly,
        "timeline": timeline,
        "total_fitur": total_fitur,
        "total_observasi_2026": total_observasi_2026,
    }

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

    return {
        "nomor": row["Nomor_str"],
        "gender": clean_text_field(row.get("Gender")),
        "wilayah": row["Wilayah"],
        "alamat": clean_text_field(row.get("Alamat")),
        "selected_model": metrics.get("selected_model", "random_forest"),
        "features": {
            "Gender": clean_text_field(row.get("Gender")),
            "Wilayah": row["Wilayah"],
            "Total_Hadir_2024": safe_float(row["Total_Hadir_2024"]),
            "Total_Hadir_2025": safe_float(row["Total_Hadir_2025"]),
            "Active_Months_2025": safe_float(row.get("Active_Months_2025")),
            "Variability_2025": safe_float(row.get("Variability_2025")),
            "Trend_H2_H1_2025": safe_float(row.get("Trend_H2_H1_2025")),
            "Rasio_Hari_Raya": safe_float(row.get("Rasio_Hari_Raya")),
            "Detail_Hari_Raya": str(row.get("Detail_Hari_Raya", "")) if pd.notna(row.get("Detail_Hari_Raya")) else "",
            "Total_Hadir_Komisi_2025": safe_float(row.get("Total_Hadir_Komisi_2025")),
            "Jumlah_Anak_Aktif_2025": safe_float(row.get("Jumlah_Anak_Aktif_2025")),
            "Anak_Berhenti": safe_float(row.get("Anak_Berhenti")),
        },
        "predictions": {
            "random_forest": {
                "probability": safe_float(row["RF_Prob"]),
                "class": row["RF_Risk_Label"],
                "threshold": metrics["models"]["random_forest"]["threshold"],
            },
            "xgboost": {
                "probability": safe_float(row["XGB_Prob"]),
                "class": row["XGB_Risk_Label"],
                "threshold": metrics["models"]["xgboost"]["threshold"],
            },
        },
        "monthly_attendance": monthly_attendance,
        "kunjungan": kunjungan_info,
    }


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

    total_anak = df["Jumlah_Anak_Aktif_2025"].sum()
    total_berhenti = df["Anak_Berhenti"].sum()
    total_komisi = (df["Total_Hadir_Komisi_2025"] > 0).sum()

    anak_df = df[(df["Jumlah_Anak_Aktif_2025"] > 0) | (df["Anak_Berhenti"] > 0)]
    anak_details = [
        {
            "nomor_ortu": row["Nomor_str"],
            "wilayah": row["Wilayah"],
            "jumlah_anak": int(row["Jumlah_Anak_Aktif_2025"]),
            "anak_berhenti": int(row["Anak_Berhenti"]),
        }
        for _, row in anak_df.iterrows()
    ]

    komisi_df = df[df["Total_Hadir_Komisi_2025"] > 0]
    komisi_details = [
        {
            "nomor_jemaat": row["Nomor_str"],
            "gender": clean_text_field(row.get("Gender")),
            "wilayah": row["Wilayah"],
        }
        for _, row in komisi_df.iterrows()
    ]

    return {
        "anak_tertaut_2025": int(total_anak),
        "anak_berhenti": int(total_berhenti),
        "jemaat_aktif_komisi": int(total_komisi),
        "total_jemaat": len(df),
        "anak_details": anak_details,
        "komisi_details": komisi_details,
    }


@app.get("/api/models")
def get_models(user: str = Depends(require_auth)):
    with DATA_LOCK:
        return DATA.get("metrics", {}).get("models", {})


@app.get("/api/shap/global")
def get_global_shap(user: str = Depends(require_auth)):
    with DATA_LOCK:
        return DATA.get("shap_global", {"random_forest": [], "xgboost": []})


# --- LIVE 11-FEATURE SINGLE-MEMBER PREDICTION (Menjawab Catatan Bu Teny #2) ---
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

    # Compute local SHAP contributions for both candidate models
    shap_rf_raw = explainer_rf.shap_values(X_proc)
    if isinstance(shap_rf_raw, list):
        rf_vec = np.asarray(shap_rf_raw[1])[0]
    elif len(np.asarray(shap_rf_raw).shape) == 3:
        rf_vec = np.asarray(shap_rf_raw)[0, :, 1]
    else:
        rf_vec = np.asarray(shap_rf_raw)[0]

    xgb_vec = np.asarray(explainer_xgb.shap_values(X_proc))[0]

    def _format_shap_items(vec: np.ndarray) -> list[dict[str, Any]]:
        items = []
        for feat, val in zip(encoded_names, vec):
            items.append(
                {
                    "feature": feat,
                    "label": feature_labels.get(feat, clean_feature_label_id(feat)),
                    "shap_value": round(float(val), 5),
                    "direction": "meningkatkan_risiko" if float(val) >= 0 else "menurunkan_risiko",
                }
            )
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


# --- DATA MANAGEMENT & RETRAINING ENDPOINTS (Menjawab Catatan Bu Lely #1) ---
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

    # Sheet 2: Panduan Atribut (11 Input + 4 Non-Input)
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

                # Attach monthly attendance matrix so MemberDetail 21-month/rolling chart stays active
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
