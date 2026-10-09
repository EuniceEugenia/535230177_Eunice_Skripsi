import pandas as pd
import numpy as np
import os
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import sys
import os
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_3e'
os.makedirs(out_dir, exist_ok=True)

# Load dataset
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)

# Features & Target
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].astype(object)

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# Load Preprocessor
preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')

# Transform data
X_train_processed = preprocessor.transform(X_train)
X_test_processed = preprocessor.transform(X_test)
feature_names = preprocessor.get_feature_names_out()

# Model Input Integrity Assertions
assert X_train_processed.shape == (748, 25), f"Expected shape (748, 26), got {X_train_processed.shape}"
assert X_test_processed.shape == (187, 25), f"Expected shape (187, 26), got {X_test_processed.shape}"
assert "Risiko_Turun" not in feature_names
assert "Nomor" not in feature_names
assert "Total_Hadir_2026" not in feature_names

# Class Imbalance Handling
train_aman = (y_train == 0).sum()
train_berisiko = (y_train == 1).sum()
scale_pos_weight_val = train_aman / train_berisiko

# Train Baseline Models
rf = RandomForestClassifier(class_weight="balanced", random_state=42)
xgb = XGBClassifier(scale_pos_weight=scale_pos_weight_val, random_state=42, eval_metric="logloss")

rf.fit(X_train_processed, y_train)
xgb.fit(X_train_processed, y_train)

# Predictions
y_pred_rf = rf.predict(X_test_processed)
y_prob_rf = rf.predict_proba(X_test_processed)[:, 1]

y_pred_xgb = xgb.predict(X_test_processed)
y_prob_xgb = xgb.predict_proba(X_test_processed)[:, 1]

# Metrics
def calculate_metrics(y_true, y_pred, y_prob):
    return {
        'Accuracy': accuracy_score(y_true, y_pred),
        'Precision': precision_score(y_true, y_pred),
        'Recall': recall_score(y_true, y_pred),
        'F1-score': f1_score(y_true, y_pred),
        'ROC-AUC': roc_auc_score(y_true, y_prob)
    }

metrics_rf = calculate_metrics(y_test, y_pred_rf, y_prob_rf)
metrics_xgb = calculate_metrics(y_test, y_pred_xgb, y_prob_xgb)

metrics_df = pd.DataFrame({'RF': metrics_rf, 'XGB': metrics_xgb})
metrics_df.to_csv(f'{out_dir}/baseline_metrics.csv')

# Confusion Matrices
def format_confusion_matrix(y_true, y_pred):
    cm = confusion_matrix(y_true, y_pred)
    return pd.DataFrame(cm, index=['Actual Aman', 'Actual Berisiko'], columns=['Predicted Aman', 'Predicted Berisiko'])

cm_rf = format_confusion_matrix(y_test, y_pred_rf)
cm_xgb = format_confusion_matrix(y_test, y_pred_xgb)

cm_rf.to_csv(f'{out_dir}/confusion_matrix_rf.csv')
cm_xgb.to_csv(f'{out_dir}/confusion_matrix_xgb.csv')

# Feature Importances
fi_rf = pd.DataFrame({'Feature': feature_names, 'Importance': rf.feature_importances_}).sort_values('Importance', ascending=False)
fi_xgb = pd.DataFrame({'Feature': feature_names, 'Importance': xgb.feature_importances_}).sort_values('Importance', ascending=False)

fi_rf.to_csv(f'{out_dir}/feature_importance_rf.csv', index=False)
fi_xgb.to_csv(f'{out_dir}/feature_importance_xgb.csv', index=False)

# Model Parameters
params_df = pd.DataFrame([
    {'Model': 'RF', 'Parameter': k, 'Value': v} for k, v in rf.get_params().items()
] + [
    {'Model': 'XGB', 'Parameter': k, 'Value': v} for k, v in xgb.get_params().items()
])
params_df.to_csv(f'{out_dir}/model_parameters.csv', index=False)

# Reproducibility Test
rf2 = RandomForestClassifier(class_weight="balanced", random_state=42)
xgb2 = XGBClassifier(scale_pos_weight=scale_pos_weight_val, random_state=42, eval_metric="logloss")
rf2.fit(X_train_processed, y_train)
xgb2.fit(X_train_processed, y_train)
y_pred_rf2 = rf2.predict(X_test_processed)
y_pred_xgb2 = xgb2.predict(X_test_processed)

rep_rf = np.array_equal(y_pred_rf, y_pred_rf2)
rep_xgb = np.array_equal(y_pred_xgb, y_pred_xgb2)

# Save Models
joblib.dump(rf, f'{model_dir}/rf_baseline.pkl')
joblib.dump(xgb, f'{model_dir}/xgb_baseline.pkl')

# Model Reload Test
rf_loaded = joblib.load(f'{model_dir}/rf_baseline.pkl')
xgb_loaded = joblib.load(f'{model_dir}/xgb_baseline.pkl')

y_pred_rf_loaded = rf_loaded.predict(X_test_processed)
y_prob_rf_loaded = rf_loaded.predict_proba(X_test_processed)[:, 1]
y_pred_xgb_loaded = xgb_loaded.predict(X_test_processed)
y_prob_xgb_loaded = xgb_loaded.predict_proba(X_test_processed)[:, 1]

load_rep_rf = np.array_equal(y_pred_rf, y_pred_rf_loaded) and np.allclose(y_prob_rf, y_prob_rf_loaded)
load_rep_xgb = np.array_equal(y_pred_xgb, y_pred_xgb_loaded) and np.allclose(y_prob_xgb, y_prob_xgb_loaded)

audit_data = [
    {'Check': 'Reproducibility RF', 'Status': rep_rf},
    {'Check': 'Reproducibility XGB', 'Status': rep_xgb},
    {'Check': 'Reload Integrity RF', 'Status': load_rep_rf},
    {'Check': 'Reload Integrity XGB', 'Status': load_rep_xgb}
]
pd.DataFrame(audit_data).to_csv(f'{out_dir}/phase_3e_audit.csv', index=False)

print("=== Class Imbalance ===")
print(f"Train Aman: {train_aman}")
print(f"Train Berisiko: {train_berisiko}")
print(f"scale_pos_weight: {scale_pos_weight_val}")
print("\n=== Baseline Metrics ===")
print(metrics_df.to_string())
print("\n=== Confusion Matrix RF ===")
print(cm_rf.to_string())
print("\n=== Confusion Matrix XGB ===")
print(cm_xgb.to_string())
print("\n=== Audit ===")
for r in audit_data:
    print(f"{r['Check']}: {r['Status']}")
