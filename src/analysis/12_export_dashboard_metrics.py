import pandas as pd
import numpy as np
import os
import joblib
import json
import shutil
from datetime import datetime
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, roc_curve
)
from sklearn.model_selection import train_test_split

import sys
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features, FEATURES, TARGET

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/dashboard'
frontend_out_dir = 'frontend/outputs/dashboard'
os.makedirs(out_dir, exist_ok=True)
os.makedirs(frontend_out_dir, exist_ok=True)

# 1. LOAD DATA & SPLIT (Frozen Test Set)
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)


X = df[FEATURES].copy()
y = df[TARGET].copy()

X["Wilayah"] = X["Wilayah"].apply(lambda x: str(int(x)) if isinstance(x, float) and pd.notna(x) else (str(x) if pd.notna(x) else 'Unknown'))
X["Gender"] = X["Gender"].fillna('Unknown').astype(str)

_, X_test, _, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# Load Models
preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')
X_test_processed = preprocessor.transform(X_test)
rf = joblib.load(f'{model_dir}/rf_final.pkl')
xgb = joblib.load(f'{model_dir}/xgb_final.pkl')
with open(f'{model_dir}/final_thresholds.json', 'r') as f:
    thresholds = json.load(f)

# 2. CALCULATE METRICS
metrics_data = {
    "generated_at": datetime.now().isoformat(),
    "test_set_size": len(y_test),
    "selected_model": "random_forest",
    "selection_rationale": {
        "primary_metric": "F1-Score (0.6061 vs 0.6019)",
        "metrics_won": "6 dari 7 metrik evaluasi test set diungguli Random Forest (Accuracy, Precision, F1-Score, Specificity, ROC-AUC, FPR)",
        "stability": "Standar deviasi F1-score lintas 5 random seed lebih rendah dan konsisten (RF SD 0.0051 vs XGB SD 0.0086)",
        "recall_comparison": "Random Forest mendeteksi 30 dari 36 jemaat berisiko (Recall 83.33%), sedangkan XGBoost mendeteksi 31 dari 36 (Recall 86.11%), selisih hanya 1 jemaat.",
        "conclusion_id": "Random Forest ditetapkan sebagai model terpilih untuk operasional dasbor karena performa F1-Score yang lebih tinggi dan generalisasi yang lebih stabil tanpa overfitting ekstrem."
    },
    "models": {}
}

def compute_model_data(model, name, threshold):
    y_prob = model.predict_proba(X_test_processed)[:, 1]
    y_pred = (y_prob >= threshold).astype(int)
    
    cm = confusion_matrix(y_test, y_pred)
    tn, fp, fn, tp = cm.ravel()
    
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    
    metrics_data["models"][name] = {
        "threshold": threshold,
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_test, y_pred, zero_division=0)),
        "specificity": float(tn / (tn + fp)),
        "roc_auc": float(roc_auc_score(y_test, y_prob)),
        "cm": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp)
        },
        "roc_curve": {
            "fpr": fpr.tolist(),
            "tpr": tpr.tolist()
        }
    }

compute_model_data(rf, "random_forest", thresholds["RF"])
compute_model_data(xgb, "xgboost", thresholds["XGB"])

# 3. SAVE JSON
metrics_path = os.path.join(out_dir, "model_metrics.json")
with open(metrics_path, 'w') as f:
    json.dump(metrics_data, f, indent=4)

# 4. SYNC TO FRONTEND FOLDER (Data files only: .csv, .json, .pkl)
print("Syncing outputs/dashboard to frontend/outputs/dashboard...")
DATA_EXTENSIONS = ('.csv', '.json', '.pkl')
for item in os.listdir(out_dir):
    src = os.path.join(out_dir, item)
    dst = os.path.join(frontend_out_dir, item)
    if os.path.isfile(src) and item.endswith(DATA_EXTENSIONS):
        shutil.copy2(src, dst)
        print(f"Copied {item}")

print("\nModel metrics successfully exported and synced!")
