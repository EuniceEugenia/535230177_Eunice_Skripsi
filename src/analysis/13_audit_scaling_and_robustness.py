import pandas as pd
import numpy as np
import os
import joblib
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import sys

# Setup directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_final'
audit_dir = 'outputs/audit'
os.makedirs(out_dir, exist_ok=True)
os.makedirs(audit_dir, exist_ok=True)

# 1. Load Data & Enhanced Features
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features

df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)

FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"

X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].apply(lambda x: str(int(x)) if isinstance(x, float) and pd.notna(x) else (str(x) if pd.notna(x) else 'Unknown'))
X["Gender"] = X["Gender"].fillna('Unknown').astype(str)

preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')
X_proc_raw = preprocessor.transform(X)

# ==========================================================
# EXPERIMENT 1: SCALING METHOD AUDIT (Scale-Invariance Proof)
# ==========================================================
print("=== RUNNING SCALING AUDIT ===")
scaler_mm = MinMaxScaler()
X_proc_mm = X_proc_raw.copy()
X_proc_mm[:, 16:] = scaler_mm.fit_transform(X_proc_raw[:, 16:])

scaler_std = StandardScaler()
X_proc_std = X_proc_raw.copy()
X_proc_std[:, 16:] = scaler_std.fit_transform(X_proc_raw[:, 16:])

cv_standard = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

def evaluate_scaling(X_data, name):
    rf_acc, rf_prec, rf_rec, rf_f1, rf_auc = [], [], [], [], []
    xgb_acc, xgb_prec, xgb_rec, xgb_f1, xgb_auc = [], [], [], [], []
    
    for tr_idx, val_idx in cv_standard.split(X_data, y):
        X_tr, X_val = X_data[tr_idx], X_data[val_idx]
        y_tr, y_val = y.iloc[tr_idx], y.iloc[val_idx]
        spw = (y_tr == 0).sum() / (y_tr == 1).sum()
        
        # RF model
        rf = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
        rf.fit(X_tr, y_tr)
        p_rf = (rf.predict_proba(X_val)[:, 1] >= 0.40).astype(int)
        prob_rf = rf.predict_proba(X_val)[:, 1]
        
        rf_acc.append(accuracy_score(y_val, p_rf))
        rf_prec.append(precision_score(y_val, p_rf, zero_division=0))
        rf_rec.append(recall_score(y_val, p_rf, zero_division=0))
        rf_f1.append(f1_score(y_val, p_rf, zero_division=0))
        rf_auc.append(roc_auc_score(y_val, prob_rf))
        
        # XGB model
        xgb = XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.1, scale_pos_weight=spw, random_state=42, eval_metric='logloss')
        xgb.fit(X_tr, y_tr)
        p_xgb = (xgb.predict_proba(X_val)[:, 1] >= 0.55).astype(int)
        prob_xgb = xgb.predict_proba(X_val)[:, 1]
        
        xgb_acc.append(accuracy_score(y_val, p_xgb))
        xgb_prec.append(precision_score(y_val, p_xgb, zero_division=0))
        xgb_rec.append(recall_score(y_val, p_xgb, zero_division=0))
        xgb_f1.append(f1_score(y_val, p_xgb, zero_division=0))
        xgb_auc.append(roc_auc_score(y_val, prob_xgb))
        
    return [
        {'Method': name, 'Model': 'Random Forest', 'Accuracy': np.mean(rf_acc), 'Precision': np.mean(rf_prec), 'Recall': np.mean(rf_rec), 'F1-Score': np.mean(rf_f1), 'ROC-AUC': np.mean(rf_auc)},
        {'Method': name, 'Model': 'XGBoost', 'Accuracy': np.mean(xgb_acc), 'Precision': np.mean(xgb_prec), 'Recall': np.mean(xgb_rec), 'F1-Score': np.mean(xgb_f1), 'ROC-AUC': np.mean(xgb_auc)}
    ]

scaling_results = []
scaling_results.extend(evaluate_scaling(X_proc_raw, 'Raw (Passthrough)'))
scaling_results.extend(evaluate_scaling(X_proc_mm, 'Min-Max Scaling'))
scaling_results.extend(evaluate_scaling(X_proc_std, 'Standard Scaling (Z-score)'))

df_scaling = pd.DataFrame(scaling_results)
df_scaling.to_csv(f'{audit_dir}/scaling_comparison_audit.csv', index=False)
print("Scaling Audit saved to:", f'{audit_dir}/scaling_comparison_audit.csv')

# ==========================================================
# EXPERIMENT 2: MULTI-SEED ROBUSTNESS ANALYSIS (Stability Proof)
# ==========================================================
print("\n=== RUNNING MULTI-SEED ROBUSTNESS AUDIT ===")
seeds = [42, 10, 2024, 7, 99]
robustness_records = []

for seed in seeds:
    cv_seed = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    
    rf_recs, rf_f1s, rf_aucs, rf_accs = [], [], [], []
    xgb_recs, xgb_f1s, xgb_aucs, xgb_accs = [], [], [], []
    
    for tr_idx, val_idx in cv_seed.split(X_proc_raw, y):
        X_tr, X_val = X_proc_raw[tr_idx], X_proc_raw[val_idx]
        y_tr, y_val = y.iloc[tr_idx], y.iloc[val_idx]
        spw = (y_tr == 0).sum() / (y_tr == 1).sum()
        
        # RF
        rf = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
        rf.fit(X_tr, y_tr)
        p_rf = (rf.predict_proba(X_val)[:, 1] >= 0.40).astype(int)
        prob_rf = rf.predict_proba(X_val)[:, 1]
        
        rf_accs.append(accuracy_score(y_val, p_rf))
        rf_recs.append(recall_score(y_val, p_rf, zero_division=0))
        rf_f1s.append(f1_score(y_val, p_rf, zero_division=0))
        rf_aucs.append(roc_auc_score(y_val, prob_rf))
        
        # XGB
        xgb = XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.1, scale_pos_weight=spw, random_state=42, eval_metric='logloss')
        xgb.fit(X_tr, y_tr)
        p_xgb = (xgb.predict_proba(X_val)[:, 1] >= 0.55).astype(int)
        prob_xgb = xgb.predict_proba(X_val)[:, 1]
        
        xgb_accs.append(accuracy_score(y_val, p_xgb))
        xgb_recs.append(recall_score(y_val, p_xgb, zero_division=0))
        xgb_f1s.append(f1_score(y_val, p_xgb, zero_division=0))
        xgb_aucs.append(roc_auc_score(y_val, prob_xgb))
        
    robustness_records.append({
        'Seed': seed, 'Model': 'Random Forest',
        'Accuracy': np.mean(rf_accs), 'Recall': np.mean(rf_recs), 'F1-Score': np.mean(rf_f1s), 'ROC-AUC': np.mean(rf_aucs)
    })
    robustness_records.append({
        'Seed': seed, 'Model': 'XGBoost',
        'Accuracy': np.mean(xgb_accs), 'Recall': np.mean(xgb_recs), 'F1-Score': np.mean(xgb_f1s), 'ROC-AUC': np.mean(xgb_aucs)
    })

df_robustness = pd.DataFrame(robustness_records)
df_robustness.to_csv(f'{out_dir}/multi_seed_robustness.csv', index=False)
print("Multi-seed robustness saved to:", f'{out_dir}/multi_seed_robustness.csv')

# Summary of Multi-Seed Stability
summary_rows = []
for model_name in ['Random Forest', 'XGBoost']:
    sub = df_robustness[df_robustness['Model'] == model_name]
    summary_rows.append({
        'Model': model_name,
        'Mean Accuracy': f"{sub['Accuracy'].mean():.4f} ± {sub['Accuracy'].std():.4f}",
        'Mean Recall': f"{sub['Recall'].mean():.4f} ± {sub['Recall'].std():.4f}",
        'Mean F1-Score': f"{sub['F1-Score'].mean():.4f} ± {sub['F1-Score'].std():.4f}",
        'Mean ROC-AUC': f"{sub['ROC-AUC'].mean():.4f} ± {sub['ROC-AUC'].std():.4f}"
    })
df_summary = pd.DataFrame(summary_rows)
df_summary.to_csv(f'{out_dir}/multi_seed_summary.csv', index=False)
print("\n=== MULTI-SEED SUMMARY ===")
print(df_summary.to_string(index=False))

# ==========================================================
# EXPERIMENT 3: BEFORE VS AFTER TRAINING PROGRESSION TABLE
# ==========================================================
# Baseline values from phase_3e on Test Set
# Final values from phase_final on Test Set
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
X_test_proc = preprocessor.transform(X_test)

best_rf = joblib.load(f'{model_dir}/rf_final.pkl')
best_xgb = joblib.load(f'{model_dir}/xgb_final.pkl')

prob_rf_test = best_rf.predict_proba(X_test_proc)[:, 1]
prob_xgb_test = best_xgb.predict_proba(X_test_proc)[:, 1]

pred_rf_final = (prob_rf_test >= 0.40).astype(int)
pred_xgb_final = (prob_xgb_test >= 0.55).astype(int)

progression = [
    {
        'Stage': '1. Baseline (Default Param, Cutoff 0.50)',
        'Model': 'Random Forest',
        'Accuracy': 0.8075, 'Precision': 0.5000, 'Recall': 0.2778, 'F1-Score': 0.3571, 'ROC-AUC': 0.8346
    },
    {
        'Stage': '1. Baseline (Default Param, Cutoff 0.50)',
        'Model': 'XGBoost',
        'Accuracy': 0.8075, 'Precision': 0.5000, 'Recall': 0.5278, 'F1-Score': 0.5135, 'ROC-AUC': 0.8024
    },
    {
        'Stage': '2. Final (Tuned Hyperparams & Optimized Threshold)',
        'Model': 'Random Forest (Cutoff 0.40)',
        'Accuracy': round(accuracy_score(y_test, pred_rf_final), 4),
        'Precision': round(precision_score(y_test, pred_rf_final), 4),
        'Recall': round(recall_score(y_test, pred_rf_final), 4),
        'F1-Score': round(f1_score(y_test, pred_rf_final), 4),
        'ROC-AUC': round(roc_auc_score(y_test, prob_rf_test), 4)
    },
    {
        'Stage': '2. Final (Tuned Hyperparams & Optimized Threshold)',
        'Model': 'XGBoost (Cutoff 0.55)',
        'Accuracy': round(accuracy_score(y_test, pred_xgb_final), 4),
        'Precision': round(precision_score(y_test, pred_xgb_final), 4),
        'Recall': round(recall_score(y_test, pred_xgb_final), 4),
        'F1-Score': round(f1_score(y_test, pred_xgb_final), 4),
        'ROC-AUC': round(roc_auc_score(y_test, prob_xgb_test), 4)
    }
]

df_progression = pd.DataFrame(progression)
df_progression.to_csv(f'{out_dir}/training_progression_before_after.csv', index=False)
print("\n=== BEFORE VS AFTER PROGRESSION TABLE ===")
print(df_progression.to_string(index=False))
