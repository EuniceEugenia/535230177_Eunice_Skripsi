"""
Shared analytical, formatting, and security helpers for both:
- Local FastAPI backend (`backend/main.py`)
- Vercel Serverless API (`frontend/api/index.py`)

Placed inside `frontend/api/` so Vercel's `frontend/` root deployment packages
this module directly without external path dependencies (KISS & DRY).
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import math
import os
import re
import ssl
import urllib.parse
import urllib.request
from typing import Any

import bcrypt
import numpy as np
import pandas as pd

ALLOWED_SHEETS_HOST = "docs.google.com"
ALLOWED_SHEETS_PATH_PREFIX = "/spreadsheets/d/"

MONTH_NAMES_ID = {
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


def safe_float(val: Any) -> float | None:
    """Convert numeric values to JSON-safe float, returning None for NaN/NA."""
    if pd.isna(val) or math.isnan(val):
        return None
    return float(val)


def load_json_optional(path: str, default: Any = None) -> Any:
    """Load JSON file if present; otherwise return default."""
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def verify_credentials(
    email: str,
    password: str,
    admin_email: str,
    admin_hash: str,
) -> bool:
    """Return True if credentials match the centralized official GKB account."""
    if email.strip().lower() != admin_email.strip().lower():
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), admin_hash.encode("utf-8"))
    except Exception:
        return False


def compute_stateless_session_token(
    email: str,
    password_hash: str,
    session_secret: str = "",
) -> str:
    """
    Derive an HMAC-SHA256 stateless session token for serverless deployments.
    Uses DASHBOARD_SESSION_SECRET when configured so knowing the password hash
    alone is insufficient to forge a session cookie.
    """
    secret_key = (session_secret or "").strip() or password_hash
    message = f"gkb-session:{email.strip().lower()}:{password_hash}"
    return hmac.new(
        secret_key.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_stateless_session_token(
    token: str | None,
    email: str,
    password_hash: str,
    session_secret: str = "",
) -> bool:
    """Constant-time verification of a serverless session cookie token."""
    if not token:
        return False
    expected = compute_stateless_session_token(email, password_hash, session_secret)
    return hmac.compare_digest(token, expected)


def validate_google_sheets_url(raw_url: str) -> bool:
    """
    Strictly allow only official HTTPS Google Sheets URLs to prevent SSRF.
    Allowed format: https://docs.google.com/spreadsheets/d/<id>...
    """
    try:
        parsed = urllib.parse.urlparse(raw_url.strip())
    except Exception:
        return False
    if parsed.scheme != "https":
        return False
    if (parsed.hostname or "").lower() != ALLOWED_SHEETS_HOST:
        return False
    if not parsed.path.startswith(ALLOWED_SHEETS_PATH_PREFIX):
        return False
    return bool(re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", parsed.path))


def resolve_sheet_csv_url(
    raw_url: str | None,
) -> tuple[str | None, str | None, str | None, str | None]:
    """
    Validate and convert a Google Sheets link into CSV export URLs.
    Returns (gviz_url, export_url, view_url, validation_error).
    """
    if not raw_url or not str(raw_url).strip():
        return None, None, None, None

    cleaned = str(raw_url).strip()
    if not validate_google_sheets_url(cleaned):
        return (
            None,
            None,
            None,
            "URL tidak valid. Hanya tautan HTTPS resmi Google Sheets "
            "(https://docs.google.com/spreadsheets/d/...) yang diizinkan.",
        )

    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", cleaned)
    if not match:
        return (
            None,
            None,
            None,
            "ID spreadsheet Google Sheets tidak ditemukan pada tautan.",
        )

    sheet_id = match.group(1)
    gid_match = re.search(r"[#&?]gid=([0-9]+)", cleaned)
    gid = gid_match.group(1) if gid_match else "0"
    gviz_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&gid={gid}"
    export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    view_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
    return gviz_url, export_url, view_url, None


def fetch_kunjungan_data(
    sheet_url: str | None = None,
    local_kunjungan_path: str | None = None,
) -> dict[str, Any]:
    """
    Fetch TPW pastoral visit status from an allowlisted Google Sheets URL
    (with standard TLS certificate verification) or fallback to local CSV.
    """
    csv_text = None
    source = "none"
    explicit_url = sheet_url.strip() if isinstance(sheet_url, str) and sheet_url.strip() else None
    effective_url = (
        explicit_url
        or os.getenv("KUNJUNGAN_SHEET_VIEW_URL")
        or os.getenv("KUNJUNGAN_SHEET_CSV_URL")
    )
    gviz_url, export_url, sheet_view_url, validation_error = resolve_sheet_csv_url(effective_url)
    fetch_error = validation_error

    # Reject explicit invalid/non-Google-Sheets URLs immediately (SSRF protection)
    if explicit_url and validation_error:
        return {
            "connected": False,
            "source": "error",
            "sheet_view_url": None,
            "error": validation_error,
            "visits": {},
            "total_recorded": 0,
            "total_visited": 0,
        }

    if gviz_url:
        ssl_ctx = ssl.create_default_context()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/csv,text/plain,*/*",
            "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
        }
        for target_endpoint in (gviz_url, export_url):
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
            except Exception as exc:
                fetch_error = str(exc)

    if csv_text is None and local_kunjungan_path and os.path.exists(local_kunjungan_path):
        try:
            with open(local_kunjungan_path, "r", encoding="utf-8") as f:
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
            str(c)
            .strip()
            .lower()
            .replace("\r", "")
            .replace("\n", "")
            .replace(" ", "_")
            .replace("-", "_")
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
        alamat_col = next((c for c in sheet_df.columns if "alamat" in c or "domisili" in c or "address" in c), None)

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
            is_visited = "sudah" in status_raw or status_raw in [
                "ya",
                "yes",
                "done",
                "selesai",
                "1",
                "true",
            ]
            tgl_raw = str(r.get(tgl_col, "")).strip() if tgl_col else ""
            petugas_raw = str(r.get(petugas_col, "")).strip() if petugas_col else ""
            catatan_raw = str(r.get(catatan_col, "")).strip() if catatan_col else ""
            alamat_raw = str(r.get(alamat_col, "")).strip() if alamat_col else ""

            visits[nomor_val] = {
                "visited": is_visited,
                "status_label": "Sudah Dikunjungi" if is_visited else "Belum Dikunjungi",
                "tanggal": tgl_raw if tgl_raw and tgl_raw.lower() != "nan" else None,
                "petugas": petugas_raw if petugas_raw and petugas_raw.lower() != "nan" else None,
                "catatan": catatan_raw if catatan_raw and catatan_raw.lower() != "nan" else None,
                "alamat": alamat_raw if alamat_raw and alamat_raw.lower() != "nan" else None,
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
    except Exception as exc:
        return {
            "connected": False,
            "source": "error",
            "error": str(exc),
            "sheet_view_url": sheet_view_url or effective_url,
            "visits": {},
            "total_recorded": 0,
            "total_visited": 0,
        }


def prepare_dashboard_dataframe(
    df: pd.DataFrame,
    metrics: dict[str, Any],
    kunjungan_paths: list[str],
) -> pd.DataFrame:
    """
    Centralized preparation of dashboard DataFrame:
    - Normalizes Wilayah labels
    - Computes RF & XGB risk labels with deterministic 'Tidak Aktif' override
    - Maps authoritative priority rankings (Peringkat 1..N)
    """
    df = df.copy()
    df["Wilayah"] = df["Wilayah"].fillna("Unknown").astype(str)
    df["Wilayah"] = df["Wilayah"].replace({"LK": "Luar Kota", "Luar Kota (Jakarta)": "Luar Kota"})

    selected_model = metrics.get("selected_model", "random_forest")
    rf_thresh = float(metrics["models"]["random_forest"]["threshold"])
    xgb_thresh = float(metrics["models"]["xgboost"]["threshold"])

    df["RF_Risk_Label"] = df["RF_Prob"].apply(lambda x: "Berisiko" if x >= rf_thresh else "Aman")
    df["XGB_Risk_Label"] = df["XGB_Prob"].apply(lambda x: "Berisiko" if x >= xgb_thresh else "Aman")

    inactive_mask = df["Total_Hadir_2025"] == 0
    df.loc[inactive_mask, "RF_Risk_Label"] = "Tidak Aktif"
    df.loc[inactive_mask, "XGB_Risk_Label"] = "Tidak Aktif"
    df["Nomor_str"] = df["Nomor"].astype(str)

    rank_map: dict[str, int] = {}
    df_ids_set = set(df["Nomor_str"].tolist())
    for kp in kunjungan_paths:
        if os.path.exists(kp):
            try:
                df_ranks = pd.read_csv(kp, usecols=["Nomor", "Peringkat"])
                if set(df_ranks["Nomor"].astype(str).tolist()) == df_ids_set:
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

    return df


def compute_global_shap_summary(
    shap_rf: np.ndarray,
    shap_xgb: np.ndarray,
    feature_names: list[str],
) -> dict[str, list[dict[str, Any]]]:
    """Compute sorted mean(|SHAP|) global importance summary for RF and XGBoost."""
    rf_matrix = shap_rf[:, :, 1] if len(shap_rf.shape) == 3 else shap_rf
    xgb_matrix = shap_xgb

    rf_mean = np.abs(rf_matrix).mean(axis=0)
    xgb_mean = np.abs(xgb_matrix).mean(axis=0)

    def _build_items(means: np.ndarray) -> list[dict[str, Any]]:
        return sorted(
            [
                {
                    "feature": feat,
                    "name": clean_feature_name(feat),
                    "mean_abs_shap": round(float(val), 6),
                }
                for feat, val in zip(feature_names, means)
            ],
            key=lambda x: x["mean_abs_shap"],
            reverse=True,
        )

    return {
        "random_forest": _build_items(rf_mean),
        "xgboost": _build_items(xgb_mean),
    }


def build_members_response(
    df: pd.DataFrame,
    selected_model: str,
    wilayah: str | None = None,
    risk_class: str | None = None,
    search: str | None = None,
    sort_by: str = "RF_Prob",
) -> dict[str, Any]:
    """Filter, sort, and serialize the member directory payload."""
    active_prob_col = "RF_Prob" if selected_model == "random_forest" else "XGB_Prob"
    effective_sort = active_prob_col if sort_by == "active" else sort_by

    filtered = df
    if wilayah:
        filtered = filtered[filtered["Wilayah"] == wilayah]
    if risk_class:
        if effective_sort == "RF_Prob":
            filtered = filtered[filtered["RF_Risk_Label"] == risk_class]
        else:
            filtered = filtered[filtered["XGB_Risk_Label"] == risk_class]
    if search:
        filtered = filtered[filtered["Nomor_str"].str.contains(search)]

    if effective_sort == active_prob_col:
        filtered = filtered.sort_values(by="Peringkat", ascending=True)
    elif effective_sort in filtered.columns:
        filtered = filtered.sort_values(by=effective_sort, ascending=False)
    else:
        filtered = filtered.sort_values(by="Peringkat", ascending=True)

    results = [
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
        for _, row in filtered.iterrows()
    ]
    return {"members": results, "total": len(results)}


def build_member_detail_response(
    row: pd.Series,
    metrics: dict[str, Any],
    kunjungan_info: dict[str, Any],
) -> dict[str, Any]:
    """Serialize individual member detail, rolling monthly attendance, and predictions."""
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
                    "label": f"{MONTH_NAMES_ID.get(mo, str(mo))} {yr}",
                    "count": val,
                    "period": "observasi" if yr == latest_year else "fitur",
                }
            )

    total_fitur = float(row.get("Total_Hadir_2024", 0)) + float(row.get("Total_Hadir_2025", 0))
    total_observasi_2026 = sum(item["count"] for item in timeline if item["period"] == "observasi")

    base_alamat = clean_text_field(row.get("Alamat"))
    synced_alamat = (kunjungan_info or {}).get("alamat")
    if isinstance(synced_alamat, str):
        synced_alamat = synced_alamat.strip()
    resolved_alamat = (
        synced_alamat
        if synced_alamat and synced_alamat != "Dirahasiakan (Privasi Jemaat)"
        else base_alamat
    )

    return {
        "nomor": row["Nomor_str"],
        "gender": clean_text_field(row.get("Gender")),
        "wilayah": row["Wilayah"],
        "alamat": resolved_alamat,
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
        "monthly_attendance": {
            "has_timeline": has_monthly,
            "timeline": timeline,
            "total_fitur": total_fitur,
            "total_observasi_2026": total_observasi_2026,
        },
        "kunjungan": kunjungan_info,
    }


def build_stats_response(df: pd.DataFrame) -> dict[str, Any]:
    """Serialize household child linkage & commission participation summary stats."""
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
