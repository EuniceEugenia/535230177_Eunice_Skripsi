from fastapi import FastAPI, HTTPException, Depends, Request, Response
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
DASHBOARD_DATA_PATH = os.path.join("outputs", "dashboard", "dashboard_data.csv")
SHAP_RF_PATH = os.path.join("outputs", "dashboard", "shap_values_rf.pkl")
SHAP_XGB_PATH = os.path.join("outputs", "dashboard", "shap_values_xgb.pkl")
FEATURE_NAMES_PATH = os.path.join("outputs", "dashboard", "feature_names.pkl")
MODEL_METRICS_PATH = os.path.join("outputs", "dashboard", "model_metrics.json")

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
        
    df = df.sort_values(by=sort_by, ascending=False)
    
    results = []
    for _, row in df.iterrows():
        results.append({
            "nomor": row["Nomor_str"],
            "gender": clean_text_field(row.get("Gender")),
            "wilayah": row["Wilayah"],
            "alamat": clean_text_field(row.get("Alamat")),
            "rf_probability": safe_float(row["RF_Prob"]),
            "rf_class": row["RF_Risk_Label"],
            "xgb_probability": safe_float(row["XGB_Prob"]),
            "xgb_class": row["XGB_Risk_Label"]
        })
    return {"members": results, "total": len(results)}

@app.get("/api/members/{nomor}")
def get_member_detail(nomor: str, user: str = Depends(require_auth)):
    df = DATA['df']
    jemaat = df[df['Nomor_str'] == nomor]
    if jemaat.empty:
        raise HTTPException(status_code=404, detail="Jemaat tidak ditemukan")
    
    row = jemaat.iloc[0]
    
    return {
        "nomor": row["Nomor_str"],
        "gender": clean_text_field(row.get("Gender")),
        "wilayah": row["Wilayah"],
        "alamat": clean_text_field(row.get("Alamat")),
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
        }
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
