import pandas as pd
import numpy as np
import os
import joblib
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_predict, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, precision_recall_curve, auc
import json
import warnings
warnings.filterwarnings('ignore')

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_final'
os.makedirs(out_dir, exist_ok=True)

# 1. LOAD DATA
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
import sys
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features
df = generate_enhanced_features(df)

FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()

# Fix types to ensure consistent preprocessing
X["Wilayah"] = X["Wilayah"].apply(lambda x: str(int(x)) if isinstance(x, float) and pd.notna(x) else (str(x) if pd.notna(x) else 'Unknown'))
X["Gender"] = X["Gender"].fillna('Unknown').astype(str)

# Train-test split (Frozen test set)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# Load existing preprocessor
preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')
X_train_processed = preprocessor.transform(X_train)
X_test_processed = preprocessor.transform(X_test)

# Class weights
train_aman = (y_train == 0).sum()
train_berisiko = (y_train == 1).sum()
scale_pos_weight_val = train_aman / train_berisiko

# 2. PHASE A - HYPERPARAMETER TUNING (CV on Train Data)
print("=== PHASE A: FINAL MODELING (TUNING) ===")

# RandomForest Grid
rf_param_grid = {
    'n_estimators': [100, 200],
    'max_depth': [None, 5, 10],
    'min_samples_leaf': [1, 5]
}
rf_base = RandomForestClassifier(class_weight='balanced', random_state=42)
rf_grid = GridSearchCV(rf_base, rf_param_grid, cv=5, scoring='f1', n_jobs=-1)
rf_grid.fit(X_train_processed, y_train)
best_rf = rf_grid.best_estimator_
print(f"Best RF params: {rf_grid.best_params_}")
with open(f'{out_dir}/rf_best_params.json', 'w') as f:
    json.dump(rf_grid.best_params_, f, indent=4)
pd.DataFrame(rf_grid.cv_results_).to_csv(f'{out_dir}/rf_cv_results.csv', index=False)

# XGBoost Grid
xgb_param_grid = {
    'n_estimators': [100, 200],
    'max_depth': [3, 5],
    'learning_rate': [0.01, 0.1]
}
xgb_base = XGBClassifier(scale_pos_weight=scale_pos_weight_val, random_state=42, eval_metric="logloss")
xgb_grid = GridSearchCV(xgb_base, xgb_param_grid, cv=5, scoring='f1', n_jobs=-1)
xgb_grid.fit(X_train_processed, y_train)
best_xgb = xgb_grid.best_estimator_
print(f"Best XGB params: {xgb_grid.best_params_}")
with open(f'{out_dir}/xgb_best_params.json', 'w') as f:
    json.dump(xgb_grid.best_params_, f, indent=4)
pd.DataFrame(xgb_grid.cv_results_).to_csv(f'{out_dir}/xgb_cv_results.csv', index=False)

# 3. PHASE B - THRESHOLD ANALYSIS (Using CV OOF probabilities)
print("\n=== PHASE B: THRESHOLD ANALYSIS ===")
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

y_train_prob_rf = cross_val_predict(best_rf, X_train_processed, y_train, cv=cv, method='predict_proba')[:, 1]
y_train_prob_xgb = cross_val_predict(best_xgb, X_train_processed, y_train, cv=cv, method='predict_proba')[:, 1]

pd.DataFrame({'OOF_Prob_RF': y_train_prob_rf, 'y_true': y_train.values}).to_csv(f'{out_dir}/rf_oof_predictions.csv', index=False)
pd.DataFrame({'OOF_Prob_XGB': y_train_prob_xgb, 'y_true': y_train.values}).to_csv(f'{out_dir}/xgb_oof_predictions.csv', index=False)

def analyze_thresholds(y_true, y_prob, name):
    thresholds = np.arange(0.20, 0.85, 0.05)
    results = []
    best_f1 = -1
    best_thresh = 0.5
    for t in thresholds:
        y_pred = (y_prob >= t).astype(int)
        cm = confusion_matrix(y_true, y_pred)
        if cm.shape == (2,2):
            tn, fp, fn, tp = cm.ravel()
        else:
            tn, fp, fn, tp = 0,0,0,0
        prec = precision_score(y_true, y_pred, zero_division=0)
        rec = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        spec = tn / (tn + fp) if (tn+fp) > 0 else 0
        results.append({
            'Threshold': round(t, 2),
            'Precision': round(prec, 4),
            'Recall': round(rec, 4),
            'F1': round(f1, 4),
            'Specificity': round(spec, 4),
            'FP': fp,
            'FN': fn
        })
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = round(t, 2)
            
    df_res = pd.DataFrame(results)
    df_res.to_csv(f'{out_dir}/thresholds_{name}.csv', index=False)
    return df_res, best_thresh

df_thresh_rf, best_t_rf = analyze_thresholds(y_train, y_train_prob_rf, 'RF')
df_thresh_xgb, best_t_xgb = analyze_thresholds(y_train, y_train_prob_xgb, 'XGB')

print(f"Selected Threshold RF: {best_t_rf} (Max CV F1)")
print(f"Selected Threshold XGB: {best_t_xgb} (Max CV F1)")

# 4. PHASE C - FINAL EVALUATION ON FROZEN TEST SET
print("\n=== PHASE C: FINAL EVALUATION ===")

def eval_final(model, X_te, y_te, thresh, name):
    y_prob = model.predict_proba(X_te)[:, 1]
    y_pred = (y_prob >= thresh).astype(int)
    
    acc = accuracy_score(y_te, y_pred)
    prec = precision_score(y_te, y_pred, zero_division=0)
    rec = recall_score(y_te, y_pred, zero_division=0)
    f1 = f1_score(y_te, y_pred, zero_division=0)
    
    cm = confusion_matrix(y_te, y_pred)
    tn, fp, fn, tp = cm.ravel()
    spec = tn / (tn + fp)
    roc = roc_auc_score(y_te, y_prob)
    pr, re, _ = precision_recall_curve(y_te, y_prob)
    pr_auc = auc(re, pr)
    
    res = {
        'Model': name,
        'Threshold': thresh,
        'Accuracy': round(acc, 4),
        'Precision Risk': round(prec, 4),
        'Recall Risk': round(rec, 4),
        'F1 Risk': round(f1, 4),
        'Specificity': round(spec, 4),
        'ROC-AUC': round(roc, 4),
        'PR-AUC': round(pr_auc, 4)
    }
    
    cm_df = pd.DataFrame(cm, index=['Actual Aman', 'Actual Berisiko'], columns=['Predicted Aman', 'Predicted Berisiko'])
    cm_df.to_csv(f'{out_dir}/final_cm_{name}.csv')
    return res

res_rf = eval_final(best_rf, X_test_processed, y_test, best_t_rf, 'RF')
res_xgb = eval_final(best_xgb, X_test_processed, y_test, best_t_xgb, 'XGB')

final_df = pd.DataFrame([res_rf, res_xgb])
final_df.to_csv(f'{out_dir}/final_metrics.csv', index=False)
print(final_df.to_string(index=False))

# Lock models
joblib.dump(best_rf, f'{model_dir}/rf_final.pkl')
joblib.dump(best_xgb, f'{model_dir}/xgb_final.pkl')
with open(f'{model_dir}/final_thresholds.json', 'w') as f:
    json.dump({'RF': best_t_rf, 'XGB': best_t_xgb}, f)

print("\nModels and artifacts successfully locked in outputs/models/")
