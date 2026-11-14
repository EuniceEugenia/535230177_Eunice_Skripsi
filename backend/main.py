from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import joblib
from contextlib import asynccontextmanager
import numpy as np
import os
import math
import bcrypt
import secrets
import json
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASHBOARD_DATA_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "dashboard_data.csv")
SHAP_RF_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "shap_values_rf.pkl")
SHAP_XGB_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "shap_values_xgb.pkl")
FEATURE_NAMES_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "feature_names.pkl")
MODEL_METRICS_PATH = os.path.join(BASE_DIR, "outputs", "dashboard", "model_metrics.json")
LOCAL_KUNJUNGAN_PATH = os.path.join(BASE_DIR, "outputs", "sheets", "kunjungan_tpw.csv")

# Auth Configuration
ADMIN_EMAIL = os.getenv("DASHBOARD_ADMIN_EMAIL", "admin@gkb-dashboard.local")
ADMIN_HASH = os.getenv("DASHBOARD_ADMIN_PASSWORD_HASH", "$2b$12$PV93Iq3bE7Ua3qseLS0jeuhdpIot/zBUG6Qw.qShgmSXEf11Lvu9S")
ACTIVE_SESSIONS = {}

# Global in-memory cache
DATA = {}

def clean_feature_name(name: str) -> str:
    cleaned = name
    if cleaned.startswith("numerical__"):
        cleaned = cleaned[len("numerical__"):]
    elif cleaned.startswith("categorical__"):
        cleaned = cleaned[len("categorical__"):]
    return cleaned.replace("_", " ")

def clean_text_field(val, default: str = "Tidak Diketahui") -> str:
    if pd.isna(val):
        return default
    cleaned = str(val).strip()
    return cleaned if cleaned else default

def load_data():
    if not os.path.exists(DASHBOARD_DATA_PATH):
        raise RuntimeError("Dashboard data not found. Run pipeline first.")
    
    df = pd.read_csv(DASHBOARD_DATA_PATH)
    df['Wilayah'] = df['Wilayah'].fillna('Unknown').astype(str)
    df['Wilayah'] = df['Wilayah'].replace({'LK': 'Luar Kota', 'Luar Kota (Jakarta)': 'Luar Kota'})
    with open(MODEL_METRICS_PATH, 'r') as f:
        metrics = json.load(f)
    DATA['metrics'] = metrics
    
    rf_thresh = metrics['models']['random_forest']['threshold']
    xgb_thresh = metrics['models']['xgboost']['threshold']

    df['RF_Risk_Label'] = df['RF_Prob'].apply(lambda x: "Berisiko" if x >= rf_thresh else "Aman")
    df['XGB_Risk_Label'] = df['XGB_Prob'].apply(lambda x: "Berisiko" if x >= xgb_thresh else "Aman")
    
    # Authoritative assignment for inactive members (Total_Hadir_2025 == 0)
    inactive_mask = df['Total_Hadir_2025'] == 0
    df.loc[inactive_mask, 'RF_Risk_Label'] = 'Tidak Aktif'
    df.loc[inactive_mask, 'XGB_Risk_Label'] = 'Tidak Aktif'
    
    df['Nomor_str'] = df['Nomor'].astype(str)
    
    # Authoritative ranking mapping (1..935) from kunjungan_tpw.csv
    rank_map = {}
    kunjungan_paths = [
        LOCAL_KUNJUNGAN_PATH,
        os.path.join(BASE_DIR, "frontend", "public", "sheets", "kunjungan_tpw.csv"),
        os.path.join(BASE_DIR, "frontend", "outputs", "sheets", "kunjungan_tpw.csv"),
    ]
    for kp in kunjungan_paths:
        if os.path.exists(kp):
            try:
                df_ranks = pd.read_csv(kp, usecols=["Nomor", "Peringkat"])
                rank_map = dict(zip(df_ranks["Nomor"].astype(str), df_ranks["Peringkat"].astype(int)))
                break
            except Exception:
                pass

    if rank_map:
        df["Peringkat"] = df["Nomor_str"].map(rank_map).fillna(9999).astype(int)
    else:
        df["Peringkat"] = range(1, len(df) + 1)

    DATA['df'] = df
    
    DATA['shap_rf'] = joblib.load(SHAP_RF_PATH)
    DATA['shap_xgb'] = joblib.load(SHAP_XGB_PATH)
    DATA['feature_names'] = joblib.load(FEATURE_NAMES_PATH)

    # Compute Global Mean Absolute SHAP once at load time
    rf_raw = DATA['shap_rf']
    if len(rf_raw.shape) == 3:
        rf_matrix = rf_raw[:, :, 1]
    else:
        rf_matrix = rf_raw
    xgb_matrix = DATA['shap_xgb']

    rf_mean = np.abs(rf_matrix).mean(axis=0)
    xgb_mean = np.abs(xgb_matrix).mean(axis=0)
    features = list(DATA['feature_names'])

    rf_items = [
        {
            "feature": feat,
            "name": clean_feature_name(feat),
            "mean_abs_shap": round(float(val), 6)
        }
        for feat, val in zip(features, rf_mean)
    ]
    rf_items.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

    xgb_items = [
        {
            "feature": feat,
            "name": clean_feature_name(feat),
            "mean_abs_shap": round(float(val), 6)
        }
        for feat, val in zip(features, xgb_mean)
    ]
    xgb_items.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

    DATA['shap_global'] = {
        "random_forest": rf_items,
        "xgboost": xgb_items
    }

@asynccontextmanager
async def lifespan(app: FastAPI):
    load_data()
    yield

app = FastAPI(title="GKB Attendance Risk Dashboard API", lifespan=lifespan)

allowed_origins = [
    "http://localhost:5173", 
    "http://127.0.0.1:5173"
]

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

def safe_float(val):
    if pd.isna(val) or math.isnan(val):
        return None
    return float(val)

# --- AUTHENTICATION ---
class LoginRequest(BaseModel):
    email: str
    password: str

@app.post("/api/auth/login")
def login(req: LoginRequest, response: Response):
    if req.email != ADMIN_EMAIL:
        raise HTTPException(status_code=401, detail="Email atau password salah.")
    
    try:
        if not bcrypt.checkpw(req.password.encode('utf-8'), ADMIN_HASH.encode('utf-8')):
            raise HTTPException(status_code=401, detail="Email atau password salah.")
    except Exception:
        raise HTTPException(status_code=401, detail="Email atau password salah.")
        
    session_id = secrets.token_hex(32)
    ACTIVE_SESSIONS[session_id] = req.email
    
    is_prod = bool(frontend_url)
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="none" if is_prod else "lax",
        secure=is_prod
    )
    return {"authenticated": True}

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

def require_auth(request: Request):
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in ACTIVE_SESSIONS:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return ACTIVE_SESSIONS[session_id]

# --- API ENDPOINTS ---
@app.get("/api/health")
def health():
    return {"status": "ok", "population": len(DATA.get('df', []))}

@app.get("/api/members")
def get_members(
    response: Response,
    wilayah: str = None,
    risk_class: str = None,
    search: str = None,
    sort_by: str = "RF_Prob",
    user: str = Depends(require_auth)
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    
    df = DATA['df']
    
    if wilayah:
        df = df[df['Wilayah'] == wilayah]
    if risk_class:
        if sort_by == "RF_Prob":
            df = df[df['RF_Risk_Label'] == risk_class]
        else:
            df = df[df['XGB_Risk_Label'] == risk_class]
    if search:
        df = df[df['Nomor_str'].str.contains(search)]
        
    if sort_by == "RF_Prob":
        df = df.sort_values(by="Peringkat", ascending=True)
    else:
        df = df.sort_values(by=sort_by, ascending=False)
    
    results = []
    for _, row in df.iterrows():
        results.append({
            "nomor": row["Nomor_str"],
            "ranking": int(row["Peringkat"]) if pd.notna(row.get("Peringkat")) else 9999,
            "gender": clean_text_field(row.get("Gender")),
            "wilayah": row["Wilayah"],
            "alamat": clean_text_field(row.get("Alamat")),
            "rf_probability": safe_float(row["RF_Prob"]),
            "rf_class": row["RF_Risk_Label"],
            "xgb_probability": safe_float(row["XGB_Prob"]),
            "xgb_class": row["XGB_Risk_Label"]
        })
    return {"members": results, "total": len(results)}

def resolve_sheet_csv_url(raw_url: str):
    """
    Mengonversi berbagai bentuk tautan Google Sheets (view/edit link)
    menjadi tautan ekspor CSV.
    Mengembalikan tuple (gviz_url, export_url, view_url).
    """
    if not raw_url or not str(raw_url).strip():
        return None, None, None
    raw_url = str(raw_url).strip()
    
    import re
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

def fetch_kunjungan_data(sheet_url: str = None):
    """
    Mengambil data kunjungan TPW baik dari Google Sheets (jika URL terdefinisi)
    maupun fallback dari file CSV lokal.
    """
    csv_text = None
    source = "none"
    effective_url = sheet_url or os.getenv("KUNJUNGAN_SHEET_VIEW_URL") or os.getenv("KUNJUNGAN_SHEET_CSV_URL")
    gviz_url, export_url, sheet_view_url = resolve_sheet_csv_url(effective_url)
    fetch_error = None
    
    if gviz_url:
        import urllib.request
        import ssl
        
        # Buat context SSL unverified agar tidak terhalang certificate policy Windows
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/csv,text/plain,*/*",
            "Accept-Language": "en-US,en;q=0.9,id;q=0.8"
        }
        
        # Coba endpoint gviz/tq terlebih dahulu (Google Visualization API paling ramah CSV)
        for target_endpoint in [gviz_url, export_url]:
            if not target_endpoint:
                continue
            try:
                req = urllib.request.Request(target_endpoint, headers=headers)
                with urllib.request.urlopen(req, timeout=5, context=ssl_ctx) as resp:
                    raw_content = resp.read().decode("utf-8")
                    # Pastikan respons bukan halaman login HTML
                    if raw_content and not raw_content.strip().startswith(("<!DOCTYPE", "<html")):
                        csv_text = raw_content
                        source = "google_sheets"
                        fetch_error = None
                        break
                    else:
                        fetch_error = "Akses Google Sheets memerlukan login. Pastikan hak akses disetel 'Siapa saja yang memiliki link dapat melihat/mengedit'."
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
            "total_visited": 0
        }
        
    import io
    try:
        sheet_df = pd.read_csv(io.StringIO(csv_text))
        # Bersihkan nama kolom dari spasi, newline (\r, \n), dan karakter khusus
        sheet_df.columns = [
            str(c).strip().lower().replace("\r", "").replace("\n", "").replace(" ", "_").replace("-", "_") 
            for c in sheet_df.columns
        ]
        
        # Cari nama kolom secara fleksibel
        nomor_col = next((c for c in sheet_df.columns if "nomor" in c or c == "id"), None)
        status_col = next((c for c in sheet_df.columns if ("status" in c and "prioritas" not in c) or "kunjungan" in c), None)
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
                "total_visited": 0
            }
            
        visits = {}
        for _, r in sheet_df.iterrows():
            nomor_val = str(r.get(nomor_col, "")).strip()
            if not nomor_val or nomor_val.lower() == "nan":
                continue
            if nomor_val.endswith(".0"):
                nomor_val = nomor_val[:-2]
                
            status_raw = str(r.get(status_col, "")).strip().lower() if status_col else ""
            is_visited = (
                "sudah" in status_raw or 
                status_raw in ["ya", "yes", "done", "selesai", "1", "true"]
            )
            
            tgl_raw = str(r.get(tgl_col, "")).strip() if tgl_col else ""
            tgl = tgl_raw if tgl_raw and tgl_raw.lower() != "nan" else None
            
            petugas_raw = str(r.get(petugas_col, "")).strip() if petugas_col else ""
            petugas = petugas_raw if petugas_raw and petugas_raw.lower() != "nan" else None
            
            catatan_raw = str(r.get(catatan_col, "")).strip() if catatan_col else ""
            catatan = catatan_raw if catatan_raw and catatan_raw.lower() != "nan" else None
            
            visits[nomor_val] = {
                "visited": is_visited,
                "status_label": "Sudah Dikunjungi" if is_visited else "Belum Dikunjungi",
                "tanggal": tgl,
                "petugas": petugas,
                "catatan": catatan
            }
            
        total_visited = sum(1 for v in visits.values() if v["visited"])
        return {
            "connected": True,
            "source": source,
            "sheet_view_url": sheet_view_url or effective_url,
            "error": fetch_error,
            "visits": visits,
            "total_recorded": len(visits),
            "total_visited": total_visited
        }
    except Exception as e:
        return {
            "connected": False,
            "source": "error",
            "error": str(e),
            "sheet_view_url": sheet_view_url or effective_url,
            "visits": {},
            "total_recorded": 0,
            "total_visited": 0
        }

@app.get("/api/kunjungan")
def get_kunjungan(sheet_url: str = None, user: str = Depends(require_auth)):
    return fetch_kunjungan_data(sheet_url=sheet_url)

@app.get("/api/kunjungan/template")
def download_kunjungan_template(user: str = Depends(require_auth)):
    for p in [
        os.path.join("outputs", "sheets", "Template_Kunjungan_TPW.xlsx"),
        os.path.join("frontend", "public", "sheets", "Template_Kunjungan_TPW.xlsx"),
        os.path.join("public", "sheets", "Template_Kunjungan_TPW.xlsx"),
    ]:
        if os.path.exists(p):
            return FileResponse(
                p,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                filename="Template_Kunjungan_TPW.xlsx"
            )
    raise HTTPException(status_code=404, detail="Template file not found")

@app.get("/api/members/{nomor}")
def get_member_detail(nomor: str, sheet_url: str = None, user: str = Depends(require_auth)):
    df = DATA['df']
    jemaat = df[df['Nomor_str'] == nomor]
    if jemaat.empty:
        raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
    
    row = jemaat.iloc[0]
    
    MONTH_NAMES_ID = {
        1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
        7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"
    }
    
    timeline = []
    # 2024 (Nov - Des: 8 Minggu)
    for m in [11, 12]:
        col = f"M_2024_{m:02d}"
        val = int(row.get(col, 0)) if pd.notna(row.get(col)) else 0
        timeline.append({
            "key": f"2024-{m:02d}",
            "year": 2024,
            "month": m,
            "label": f"{MONTH_NAMES_ID[m]} 2024",
            "count": val,
            "period": "fitur"
        })
    # 2025 (Jan - Des: 52 Minggu)
    for m in range(1, 13):
        col = f"M_2025_{m:02d}"
        val = int(row.get(col, 0)) if pd.notna(row.get(col)) else 0
        timeline.append({
            "key": f"2025-{m:02d}",
            "year": 2025,
            "month": m,
            "label": f"{MONTH_NAMES_ID[m]} 2025",
            "count": val,
            "period": "fitur"
        })
    # 2026 (Jan - 19 Jul: 29 Minggu)
    for m in range(1, 8):
        col = f"M_2026_{m:02d}"
        val = int(row.get(col, 0)) if pd.notna(row.get(col)) else 0
        timeline.append({
            "key": f"2026-{m:02d}",
            "year": 2026,
            "month": m,
            "label": f"{MONTH_NAMES_ID[m]} 2026",
            "count": val,
            "period": "observasi"
        })
        
    total_fitur = float(row.get("Total_Hadir_2024", 0)) + float(row.get("Total_Hadir_2025", 0))
    total_observasi_2026 = sum(item["count"] for item in timeline if item["year"] == 2026)
    
    monthly_attendance = {
        "timeline": timeline,
        "total_fitur": total_fitur,
        "total_observasi_2026": total_observasi_2026
    }
    
    kunjungan_data = fetch_kunjungan_data(sheet_url=sheet_url)
    kunjungan_info = kunjungan_data.get("visits", {}).get(nomor, {
        "visited": False,
        "status_label": "Belum Dikunjungi",
        "tanggal": None,
        "petugas": None,
        "catatan": None
    })
    
    return {
        "nomor": row["Nomor_str"],
        "gender": clean_text_field(row.get("Gender")),
        "wilayah": row["Wilayah"],
        "alamat": clean_text_field(row.get("Alamat")),
        "selected_model": "random_forest",
        "features": {
            "Total_Hadir_2024": safe_float(row["Total_Hadir_2024"]),
            "Total_Hadir_2025": safe_float(row["Total_Hadir_2025"]),
            "Active_Months_2025": safe_float(row.get("Active_Months_2025")),
            "Variability_2025": safe_float(row.get("Variability_2025")),
            "Trend_H2_H1_2025": safe_float(row.get("Trend_H2_H1_2025")),
            "Rasio_Hari_Raya": safe_float(row.get("Rasio_Hari_Raya")),
            "Detail_Hari_Raya": str(row.get("Detail_Hari_Raya", "")),
            "Total_Hadir_Komisi_2025": safe_float(row.get("Total_Hadir_Komisi_2025")),
            "Jumlah_Anak_Aktif_2025": safe_float(row.get("Jumlah_Anak_Aktif_2025")),
            "Anak_Berhenti": safe_float(row.get("Anak_Berhenti")),
        },
        "predictions": {
            "random_forest": {
                "probability": safe_float(row["RF_Prob"]),
                "class": row["RF_Risk_Label"],
                "threshold": DATA['metrics']['models']['random_forest']['threshold']
            },
            "xgboost": {
                "probability": safe_float(row["XGB_Prob"]),
                "class": row["XGB_Risk_Label"],
                "threshold": DATA['metrics']['models']['xgboost']['threshold']
            }
        },
        "monthly_attendance": monthly_attendance,
        "kunjungan": kunjungan_info
    }

@app.get("/api/members/{nomor}/shap")
def get_member_shap(nomor: str, user: str = Depends(require_auth)):
    df = DATA['df']
    jemaat_idx_list = df.index[df['Nomor_str'] == nomor].tolist()
    if not jemaat_idx_list:
        raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
    
    jemaat_idx = jemaat_idx_list[0]
    
    shap_rf = DATA['shap_rf']
    shap_xgb = DATA['shap_xgb']
    
    if len(shap_rf.shape) == 3:
        rf_contrib = shap_rf[jemaat_idx, :, 1]
    else:
        rf_contrib = shap_rf[jemaat_idx]
        
    xgb_contrib = shap_xgb[jemaat_idx]
    
    return {
        "nomor": nomor,
        "features": list(DATA['feature_names']),
        "random_forest_shap": rf_contrib.tolist(),
        "xgboost_shap": xgb_contrib.tolist()
    }

@app.get("/api/stats")
def get_stats(user: str = Depends(require_auth)):
    df = DATA['df']
    total_anak = df['Jumlah_Anak_Aktif_2025'].sum()
    total_berhenti = df['Anak_Berhenti'].sum()
    total_komisi = (df['Total_Hadir_Komisi_2025'] > 0).sum()
    
    anak_df = df[(df['Jumlah_Anak_Aktif_2025'] > 0) | (df['Anak_Berhenti'] > 0)]
    anak_details = []
    for _, row in anak_df.iterrows():
        anak_details.append({
            "nomor_ortu": row['Nomor_str'],
            "wilayah": row['Wilayah'],
            "jumlah_anak": int(row['Jumlah_Anak_Aktif_2025']),
            "anak_berhenti": int(row['Anak_Berhenti'])
        })
        
    komisi_df = df[df['Total_Hadir_Komisi_2025'] > 0]
    komisi_details = []
    for _, row in komisi_df.iterrows():
        komisi_details.append({
            "nomor_jemaat": row['Nomor_str'],
            "gender": clean_text_field(row.get("Gender")),
            "wilayah": row['Wilayah']
        })
        
    return {
        "anak_tertaut_2025": int(total_anak),
        "anak_berhenti": int(total_berhenti),
        "jemaat_aktif_komisi": int(total_komisi),
        "total_jemaat": len(df),
        "anak_details": anak_details,
        "komisi_details": komisi_details
    }

@app.get("/api/models")
def get_models(user: str = Depends(require_auth)):
    return DATA.get('metrics', {}).get('models', {})

@app.get("/api/shap/global")
def get_global_shap(user: str = Depends(require_auth)):
    return DATA.get('shap_global', {"random_forest": [], "xgboost": []})
