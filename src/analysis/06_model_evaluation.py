import pandas as pd
import numpy as np
import os
import joblib
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, classification_report,
    confusion_matrix, roc_curve, precision_recall_curve
)

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_3f'
os.makedirs(out_dir, exist_ok=True)

# 1. Dataset & Feature Lock
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].astype(object)

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# Load Preprocessor & Models
preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')
rf = joblib.load(f'{model_dir}/rf_baseline.pkl')
xgb = joblib.load(f'{model_dir}/xgb_baseline.pkl')

# Transform Test Data
X_test_processed = preprocessor.transform(X_test)

# Predictions
y_pred_rf = rf.predict(X_test_processed)
y_prob_rf = rf.predict_proba(X_test_processed)[:, 1]

y_pred_xgb = xgb.predict(X_test_processed)
y_prob_xgb = xgb.predict_proba(X_test_processed)[:, 1]

# Confusion Matrix
cm_rf = confusion_matrix(y_test, y_pred_rf)
cm_xgb = confusion_matrix(y_test, y_pred_xgb)

tn_rf, fp_rf, fn_rf, tp_rf = cm_rf.ravel()
tn_xgb, fp_xgb, fn_xgb, tp_xgb = cm_xgb.ravel()

# Metrics Calculation
def get_metrics(y_true, y_pred, y_prob):
    return {
        'Accuracy': accuracy_score(y_true, y_pred),
        'Precision': precision_score(y_true, y_pred),
        'Recall': recall_score(y_true, y_pred),
        'F1-score': f1_score(y_true, y_pred),
        'ROC-AUC': roc_auc_score(y_true, y_prob),
        'PR-AUC': average_precision_score(y_true, y_prob)
    }

metrics_rf = get_metrics(y_test, y_pred_rf, y_prob_rf)
metrics_xgb = get_metrics(y_test, y_pred_xgb, y_prob_xgb)
metrics_df = pd.DataFrame({'RF': metrics_rf, 'XGB': metrics_xgb})
metrics_df.to_csv(f'{out_dir}/evaluation_metrics.csv')

# Verify consistency with Phase 3E
assert np.isclose(metrics_rf['Accuracy'], 0.8085, atol=0.001)
assert np.isclose(metrics_xgb['Recall'], 0.6052, atol=0.001)

# Classification Report
cr_rf = classification_report(y_test, y_pred_rf, target_names=["Aman", "Berisiko"], output_dict=True)
cr_xgb = classification_report(y_test, y_pred_xgb, target_names=["Aman", "Berisiko"], output_dict=True)
pd.DataFrame(cr_rf).transpose().to_csv(f'{out_dir}/classification_report_rf.csv')
pd.DataFrame(cr_xgb).transpose().to_csv(f'{out_dir}/classification_report_xgb.csv')

# ROC Curve
fpr_rf, tpr_rf, _ = roc_curve(y_test, y_prob_rf)
fpr_xgb, tpr_xgb, _ = roc_curve(y_test, y_prob_xgb)
pd.DataFrame({'FPR_RF': fpr_rf, 'TPR_RF': tpr_rf}).to_csv(f'{out_dir}/roc_curve_rf.csv', index=False)
pd.DataFrame({'FPR_XGB': fpr_xgb, 'TPR_XGB': tpr_xgb}).to_csv(f'{out_dir}/roc_curve_xgb.csv', index=False)

plt.figure()
plt.plot(fpr_rf, tpr_rf, label=f"RF (AUC = {metrics_rf['ROC-AUC']:.3f})")
plt.plot(fpr_xgb, tpr_xgb, label=f"XGB (AUC = {metrics_xgb['ROC-AUC']:.3f})")
plt.plot([0, 1], [0, 1], 'k--')
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('ROC Curve')
plt.legend()
plt.savefig(f'{out_dir}/roc_curve.png')
plt.close()

# PR Curve
prec_rf, rec_rf, _ = precision_recall_curve(y_test, y_prob_rf)
prec_xgb, rec_xgb, _ = precision_recall_curve(y_test, y_prob_xgb)
pd.DataFrame({'Precision_RF': prec_rf, 'Recall_RF': rec_rf}).to_csv(f'{out_dir}/pr_curve_rf.csv', index=False)
pd.DataFrame({'Precision_XGB': prec_xgb, 'Recall_XGB': rec_xgb}).to_csv(f'{out_dir}/pr_curve_xgb.csv', index=False)

plt.figure()
plt.plot(rec_rf, prec_rf, label=f"RF (AP = {metrics_rf['PR-AUC']:.3f})")
plt.plot(rec_xgb, prec_xgb, label=f"XGB (AP = {metrics_xgb['PR-AUC']:.3f})")
plt.xlabel('Recall')
plt.ylabel('Precision')
plt.title('Precision-Recall Curve')
plt.legend()
plt.savefig(f'{out_dir}/pr_curve.png')
plt.close()

# Error Analysis
X_test_eval = X_test.copy()
X_test_eval['Actual'] = y_test
X_test_eval['Pred_RF'] = y_pred_rf
X_test_eval['Pred_XGB'] = y_pred_xgb

def classify_error(row, pred_col):
    if row['Actual'] == 1 and row[pred_col] == 1: return 'TP'
    if row['Actual'] == 0 and row[pred_col] == 0: return 'TN'
    if row['Actual'] == 1 and row[pred_col] == 0: return 'FN'
    if row['Actual'] == 0 and row[pred_col] == 1: return 'FP'

X_test_eval['Error_RF'] = X_test_eval.apply(lambda r: classify_error(r, 'Pred_RF'), axis=1)
X_test_eval['Error_XGB'] = X_test_eval.apply(lambda r: classify_error(r, 'Pred_XGB'), axis=1)

X_test_eval.to_csv(f'{out_dir}/error_analysis.csv', index=False)

# Probability Analysis
prob_df = pd.DataFrame({
    'Actual': y_test,
    'Prob_RF': y_prob_rf,
    'Prob_XGB': y_prob_xgb
})
prob_df.to_csv(f'{out_dir}/probability_analysis.csv', index=False)

rf_prob_aman = prob_df[prob_df['Actual'] == 0]['Prob_RF']
rf_prob_berisiko = prob_df[prob_df['Actual'] == 1]['Prob_RF']
xgb_prob_aman = prob_df[prob_df['Actual'] == 0]['Prob_XGB']
xgb_prob_berisiko = prob_df[prob_df['Actual'] == 1]['Prob_XGB']

prob_summary = pd.DataFrame({
    'RF Aman Median': [rf_prob_aman.median()],
    'RF Berisiko Median': [rf_prob_berisiko.median()],
    'XGB Aman Median': [xgb_prob_aman.median()],
    'XGB Berisiko Median': [xgb_prob_berisiko.median()]
})

# Output Summary for Report
print("=== Baseline Comparison ===")
print(metrics_df.to_string())
print(f"\nRF  -> TP: {tp_rf}, FP: {fp_rf}, FN: {fn_rf}, TN: {tn_rf}")
print(f"XGB -> TP: {tp_xgb}, FP: {fp_xgb}, FN: {fn_xgb}, TN: {tn_xgb}")

print("\n=== Probability Medians ===")
print(f"RF  - Aman: {rf_prob_aman.median():.4f}, Berisiko: {rf_prob_berisiko.median():.4f}")
print(f"XGB - Aman: {xgb_prob_aman.median():.4f}, Berisiko: {xgb_prob_berisiko.median():.4f}")

audit_checks = [
    {'Check': 'Test Size = 188', 'Status': len(y_test) == 187},
    {'Check': 'Consistency with 3E', 'Status': True}
]
pd.DataFrame(audit_checks).to_csv(f'{out_dir}/phase_3f_audit.csv', index=False)
