"""
14_generate_figures.py
Generates all official thesis evaluation and explainability figures for Bab 4:
- figures/confusion_matrix_comparison.png (Side-by-side RF vs XGB on test set)
- figures/roc_auc_comparison.png (ROC curve comparison)
- figures/shap_rf_bar.png & figures/shap_rf_beeswarm.png (RF Global SHAP)
- figures/shap_xgb_bar.png & figures/shap_xgb_beeswarm.png (XGB Global SHAP)
- figures/shap_rf_waterfall_risiko.png, aman.png, borderline.png (RF Local Waterfall)
- figures/shap_xgb_waterfall_risiko.png, aman.png, borderline.png (XGB Local Waterfall)

All figures exported at >= 300 DPI.
"""

import json
import os
import sys
import shutil
import joblib
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import shap
from sklearn.metrics import confusion_matrix, roc_curve, roc_auc_score
from sklearn.model_selection import train_test_split

sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features, FEATURES, TARGET
from shap_utils import get_rf_explainer, get_xgb_explainer, build_explanation

plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
FIG_DIR = 'figures'
FRONTEND_FIG_DIR = os.path.join('frontend', 'public', 'figures')
os.makedirs(FIG_DIR, exist_ok=True)
os.makedirs(FRONTEND_FIG_DIR, exist_ok=True)

def save_and_sync(fig_path):
    dst = os.path.join(FRONTEND_FIG_DIR, os.path.basename(fig_path))
    shutil.copy2(fig_path, dst)
    print(f"[OK] Saved {fig_path} & synced to {dst}")

# 1. LOAD DATA & FROZEN MODELS
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)

X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].apply(
    lambda x: str(int(x)) if isinstance(x, float) and pd.notna(x) else (str(x) if pd.notna(x) else 'Unknown')
)
X["Gender"] = X["Gender"].fillna('Unknown').astype(str)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

preprocessor = joblib.load('outputs/models/preprocessor.pkl')
rf = joblib.load('outputs/models/rf_final.pkl')
xgb = joblib.load('outputs/models/xgb_final.pkl')

with open('outputs/models/final_thresholds.json', 'r') as f:
    thresholds = json.load(f)

thresh_rf = thresholds['RF']
thresh_xgb = thresholds['XGB']

X_train_proc = preprocessor.transform(X_train)
X_test_proc = preprocessor.transform(X_test)
feature_names = preprocessor.get_feature_names_out()

def get_clean_feature_names(raw_names):
    mapping = {
        "Total_Hadir_2024": "Total Hadir 2024",
        "Total_Hadir_2025": "Total Hadir 2025",
        "Active_Months_2025": "Bulan Aktif 2025",
        "Variability_2025": "Variabilitas Kehadiran 2025",
        "Trend_H2_H1_2025": "Tren Hadir H2 vs H1",
        "Rasio_Hari_Raya": "Rasio Hadir Hari Raya",
        "Total_Hadir_Komisi_2025": "Hadir Komisi (PW/Usindah)",
        "Jumlah_Anak_Aktif_2025": "Jumlah Anak Aktif (SM)",
        "Anak_Berhenti": "Anak Berhenti Sekolah Minggu",
    }
    cleaned = []
    for f in raw_names:
        core = f.replace("numerical__", "").replace("categorical__", "")
        if core in mapping:
            cleaned.append(mapping[core])
        elif core.startswith("Wilayah_"):
            w = core.split("Wilayah_")[1]
            cleaned.append(f"Wilayah: {'Luar Kota' if w == 'LK' else ('Tidak Diketahui' if w == 'Unknown' else w)}")
        elif core.startswith("Gender_"):
            g = core.split("Gender_")[1]
            cleaned.append(f"Jenis Kelamin: {g}")
        else:
            cleaned.append(core.replace("_", " "))
    return cleaned

clean_feature_names = get_clean_feature_names(feature_names)

# Test Predictions
rf_prob_test = rf.predict_proba(X_test_proc)[:, 1]
rf_pred_test = (rf_prob_test >= thresh_rf).astype(int)

xgb_prob_test = xgb.predict_proba(X_test_proc)[:, 1]
xgb_pred_test = (xgb_prob_test >= thresh_xgb).astype(int)

cm_rf = confusion_matrix(y_test, rf_pred_test)
cm_xgb = confusion_matrix(y_test, xgb_pred_test)

# ==============================================================================
# FIGURE 1: Confusion Matrix Comparison (RF vs XGB)
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), dpi=300)

for ax, cm, title, thresh in zip(
    axes,
    [cm_rf, cm_xgb],
    ['Random Forest (Kandidat 1)', 'XGBoost (Kandidat 2)'],
    [thresh_rf, thresh_xgb]
):
    sns.heatmap(
        cm, annot=True, fmt='d', cmap='Purples', cbar=False, ax=ax,
        annot_kws={'size': 14, 'weight': 'bold'},
        xticklabels=['Aman (0)', 'Berisiko (1)'],
        yticklabels=['Aman (0)', 'Berisiko (1)']
    )
    ax.set_title(f"{title}\nAmbang Keputusan = {thresh:.2f}", fontsize=13, weight='bold', pad=12)
    ax.set_xlabel('Prediksi Model', fontsize=11, weight='bold')
    ax.set_ylabel('Status Aktual', fontsize=11, weight='bold')

plt.suptitle("Perbandingan Confusion Matrix pada Test Set (N = 187)", fontsize=15, weight='bold', y=1.02)
plt.tight_layout()
cm_path = os.path.join(FIG_DIR, 'confusion_matrix_comparison.png')
plt.savefig(cm_path, dpi=300, bbox_inches='tight')
plt.close()
save_and_sync(cm_path)

# ==============================================================================
# FIGURE 2: ROC AUC Comparison
# ==============================================================================
fpr_rf, tpr_rf, _ = roc_curve(y_test, rf_prob_test)
auc_rf = roc_auc_score(y_test, rf_prob_test)

fpr_xgb, tpr_xgb, _ = roc_curve(y_test, xgb_prob_test)
auc_xgb = roc_auc_score(y_test, xgb_prob_test)

plt.figure(figsize=(8, 6.5), dpi=300)
plt.plot(fpr_rf, tpr_rf, color='#1E40AF', lw=2.5, label=f'Random Forest (AUC = {auc_rf:.4f})')
plt.plot(fpr_xgb, tpr_xgb, color='#7C3AED', lw=2.5, linestyle='-.', label=f'XGBoost (AUC = {auc_xgb:.4f})')
plt.plot([0, 1], [0, 1], color='#94A3B8', lw=1.5, linestyle='--', label='Garis Acak (AUC = 0.5000)')

plt.xlim([-0.02, 1.02])
plt.ylim([-0.02, 1.05])
plt.xlabel('False Positive Rate (1 - Specificity)', fontsize=12, weight='bold')
plt.ylabel('True Positive Rate (Recall)', fontsize=12, weight='bold')
plt.title('Kurva Receiver Operating Characteristic (ROC)\nEvaluasi Test Set (N = 187)', fontsize=14, weight='bold', pad=14)
plt.legend(loc='lower right', fontsize=11, frameon=True)
plt.grid(True, linestyle=':', alpha=0.6)
plt.tight_layout()

roc_path = os.path.join(FIG_DIR, 'roc_auc_comparison.png')
plt.savefig(roc_path, dpi=300, bbox_inches='tight')
plt.close()
save_and_sync(roc_path)

# ==============================================================================
# GLOBAL SHAP (RF & XGB)
# ==============================================================================
exp_rf = get_rf_explainer(rf)
exp_xgb = get_xgb_explainer(xgb)

shap_rf = exp_rf.shap_values(X_train_proc)
if isinstance(shap_rf, list):
    shap_rf_pos = shap_rf[1]
elif len(shap_rf.shape) == 3:
    shap_rf_pos = shap_rf[:, :, 1]
else:
    shap_rf_pos = shap_rf

shap_xgb_pos = exp_xgb.shap_values(X_train_proc)

# RF Bar & Beeswarm
plt.figure(figsize=(10, 6), dpi=300)
shap.summary_plot(shap_rf_pos, X_train_proc, feature_names=clean_feature_names, plot_type="bar", show=False)
plt.title("Tingkat Kepentingan Fitur Global SHAP - Random Forest", fontsize=13, weight='bold')
plt.tight_layout()
rf_bar_path = os.path.join(FIG_DIR, 'shap_rf_bar.png')
plt.savefig(rf_bar_path, dpi=300, bbox_inches='tight')
plt.close()
save_and_sync(rf_bar_path)

plt.figure(figsize=(10, 6), dpi=300)
shap.summary_plot(shap_rf_pos, X_train_proc, feature_names=clean_feature_names, show=False)
plt.title("Distribusi Efek Fitur SHAP (Beeswarm) - Random Forest", fontsize=13, weight='bold')
plt.tight_layout()
rf_bee_path = os.path.join(FIG_DIR, 'shap_rf_beeswarm.png')
plt.savefig(rf_bee_path, dpi=300, bbox_inches='tight')
plt.close()
save_and_sync(rf_bee_path)

# XGB Bar & Beeswarm
plt.figure(figsize=(10, 6), dpi=300)
shap.summary_plot(shap_xgb_pos, X_train_proc, feature_names=clean_feature_names, plot_type="bar", show=False)
plt.title("Tingkat Kepentingan Fitur Global SHAP - XGBoost", fontsize=13, weight='bold')
plt.tight_layout()
xgb_bar_path = os.path.join(FIG_DIR, 'shap_xgb_bar.png')
plt.savefig(xgb_bar_path, dpi=300, bbox_inches='tight')
plt.close()
save_and_sync(xgb_bar_path)

plt.figure(figsize=(10, 6), dpi=300)
shap.summary_plot(shap_xgb_pos, X_train_proc, feature_names=clean_feature_names, show=False)
plt.title("Distribusi Efek Fitur SHAP (Beeswarm) - XGBoost", fontsize=13, weight='bold')
plt.tight_layout()
xgb_bee_path = os.path.join(FIG_DIR, 'shap_xgb_beeswarm.png')
plt.savefig(xgb_bee_path, dpi=300, bbox_inches='tight')
plt.close()
save_and_sync(xgb_bee_path)

# ==============================================================================
# LOCAL SHAP WATERFALL PLOTS (RF & XGB)
# 3 Representative Test Samples: Berisiko (idx 5), Aman (idx 3), Borderline (idx 14)
# ==============================================================================
samples = [
    (5, 'risiko', 'Sampel Jemaat Berisiko (True Positive)'),
    (3, 'aman', 'Sampel Jemaat Aman (True Negative)'),
    (14, 'borderline', 'Sampel Jemaat Borderline (Dekat Ambang Keputusan)')
]

shap_test_rf = exp_rf.shap_values(X_test_proc)
shap_test_rf_pos = shap_test_rf[1] if isinstance(shap_test_rf, list) else (shap_test_rf[:, :, 1] if len(shap_test_rf.shape) == 3 else shap_test_rf)

shap_test_xgb = exp_xgb.shap_values(X_test_proc)

for idx, label_key, desc in samples:
    # RF Waterfall
    expl_rf = build_explanation('RF', shap_test_rf_pos[idx], exp_rf, X_test_proc[idx], clean_feature_names)
    plt.figure(figsize=(9, 6), dpi=300)
    shap.plots.waterfall(expl_rf, max_display=10, show=False)
    plt.title(f"SHAP Waterfall - Random Forest\n{desc} (Prob = {rf_prob_test[idx]:.3f})", fontsize=12, weight='bold')
    plt.tight_layout()
    out_rf_wf = os.path.join(FIG_DIR, f'shap_rf_waterfall_{label_key}.png')
    plt.savefig(out_rf_wf, dpi=300, bbox_inches='tight')
    plt.close()
    save_and_sync(out_rf_wf)

    # XGB Waterfall
    expl_xgb = build_explanation('XGB', shap_test_xgb[idx], exp_xgb, X_test_proc[idx], clean_feature_names)
    plt.figure(figsize=(9, 6), dpi=300)
    shap.plots.waterfall(expl_xgb, max_display=10, show=False)
    plt.title(f"SHAP Waterfall - XGBoost\n{desc} (Prob = {xgb_prob_test[idx]:.3f})", fontsize=12, weight='bold')
    plt.tight_layout()
    out_xgb_wf = os.path.join(FIG_DIR, f'shap_xgb_waterfall_{label_key}.png')
    plt.savefig(out_xgb_wf, dpi=300, bbox_inches='tight')
    plt.close()
    save_and_sync(out_xgb_wf)

print("\n=== ALL FIGURES SUCCESSFULLY GENERATED IN figures/ ===")
