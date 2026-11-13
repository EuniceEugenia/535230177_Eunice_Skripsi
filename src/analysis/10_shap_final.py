import pandas as pd
import numpy as np
import os
import joblib
import shap
import json
import warnings
warnings.filterwarnings('ignore')

import builtins
old_float = builtins.float
def patched_float(x):
    if isinstance(x, str) and x.startswith('['):
        return old_float(x.strip('[]'))
    return old_float(x)
shap.explainers._tree.float = patched_float

model_dir = 'outputs/models'
out_dir = 'outputs/dashboard'
os.makedirs(out_dir, exist_ok=True)

# 1. LOAD DATA
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
import sys
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features, generate_monthly_attendance_matrix
df = generate_enhanced_features(df)

FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"

X = df[FEATURES].copy()
X["Wilayah"] = X["Wilayah"].apply(lambda x: str(int(x)) if isinstance(x, float) and pd.notna(x) else (str(x) if pd.notna(x) else 'Unknown'))
X["Gender"] = X["Gender"].fillna('Unknown').astype(str)

preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')
X_processed = preprocessor.transform(X)
feature_names = preprocessor.get_feature_names_out()

rf = joblib.load(f'{model_dir}/rf_final.pkl')
xgb = joblib.load(f'{model_dir}/xgb_final.pkl')

with open(f'{model_dir}/final_thresholds.json', 'r') as f:
    thresholds = json.load(f)

# 2. PREDICTIONS
rf_prob = rf.predict_proba(X_processed)[:, 1]
rf_pred = (rf_prob >= thresholds['RF']).astype(int)

xgb_prob = xgb.predict_proba(X_processed)[:, 1]
xgb_pred = (xgb_prob >= thresholds['XGB']).astype(int)

# 3. SAVE DASHBOARD DATA
df_dash = df[['Nomor', 'Gender', 'Alamat', 'Wilayah', 'Total_Hadir_2024', 'Total_Hadir_2025',
              'Active_Months_2025', 'Variability_2025', 'Trend_H2_H1_2025', 'Rasio_Hari_Raya', 'Detail_Hari_Raya',
              'Total_Hadir_Komisi_2025', 'Jumlah_Anak_Aktif_2025', 'Anak_Berhenti', TARGET]].copy()
df_dash['RF_Prob'] = rf_prob
df_dash['RF_Pred'] = rf_pred
df_dash['XGB_Prob'] = xgb_prob
df_dash['XGB_Pred'] = xgb_pred

# Append monthly attendance (2024 Nov-Dec, 2025 Jan-Dec, 2026 Jan-Jul)
df_monthly = generate_monthly_attendance_matrix(df_dash['Nomor'].tolist())
for col in df_monthly.columns:
    df_dash[col] = df_monthly[col].values

df_dash.to_csv(f'{out_dir}/dashboard_data.csv', index=False)

# Export clean Indonesian feature labels for dashboard
feature_labels = {}
for feat in feature_names:
    clean = feat
    if clean.startswith("numerical__"):
        clean = clean[len("numerical__"):]
    elif clean.startswith("categorical__"):
        clean = clean[len("categorical__"):]
    
    if clean.startswith("Gender_"):
        label = f"Jenis Kelamin: {clean.split('_')[1]}"
    elif clean.startswith("Wilayah_"):
        w = clean.split('_')[1]
        w_label = "Luar Kota" if w == "LK" else ("Tidak Diketahui" if w == "Unknown" else f"Wilayah {w}")
        label = f"Domisili: {w_label}"
    elif clean == "Total_Hadir_2024":
        label = "Total Hadir 2024 (10 Nov - 31 Des)"
    elif clean == "Total_Hadir_2025":
        label = "Total Hadir 2025 (Setahun Penuh)"
    elif clean == "Active_Months_2025":
        label = "Jumlah Bulan Aktif 2025"
    elif clean == "Variability_2025":
        label = "Variabilitas Presensi 2025"
    elif clean == "Trend_H2_H1_2025":
        label = "Tren Semester 2 vs 1 (2025)"
    elif clean == "Rasio_Hari_Raya":
        label = "Rasio Hadir Hari Raya"
    elif clean == "Total_Hadir_Komisi_2025":
        label = "Kehadiran Komisi (PW/Usindah)"
    elif clean == "Jumlah_Anak_Aktif_2025":
        label = "Jumlah Anak Aktif 2025"
    elif clean == "Anak_Berhenti":
        label = "Anak Berhenti Hadir"
    else:
        label = clean.replace("_", " ")
    feature_labels[feat] = label

with open(f'{out_dir}/feature_labels.json', 'w', encoding='utf-8') as f:
    json.dump(feature_labels, f, indent=2, ensure_ascii=False)

# 4. SHAP EXPLAINERS
# Initialize explainers
explainer_rf = shap.TreeExplainer(rf)
explainer_xgb = shap.TreeExplainer(xgb.get_booster())

# Compute global SHAP values
shap_values_rf = explainer_rf.shap_values(X_processed)
shap_values_xgb = explainer_xgb.shap_values(X_processed)

# Handle RF output format (often list for binary classification)
if isinstance(shap_values_rf, list):
    shap_values_rf = shap_values_rf[1]

# Save explainers and values
joblib.dump(explainer_rf, f'{out_dir}/explainer_rf.pkl')
joblib.dump(explainer_xgb, f'{out_dir}/explainer_xgb.pkl')
joblib.dump(shap_values_rf, f'{out_dir}/shap_values_rf.pkl')
joblib.dump(shap_values_xgb, f'{out_dir}/shap_values_xgb.pkl')
joblib.dump(X_processed, f'{out_dir}/X_processed.pkl')
joblib.dump(feature_names, f'{out_dir}/feature_names.pkl')

print("SHAP values and Dashboard data successfully generated and locked in outputs/dashboard/")
