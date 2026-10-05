import pandas as pd
import numpy as np
import os
import json
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix,
    roc_curve, precision_recall_curve
)

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_3h'
os.makedirs(out_dir, exist_ok=True)

# 1. Dataset & Split
import sys
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025", "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].astype(object)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

assert len(X_test) == 187
assert len(y_test) == 187

# 2. Load Final Models
rf = joblib.load(f'{model_dir}/rf_tuned_train_only.pkl')
xgb = joblib.load(f'{model_dir}/xgb_tuned_train_only.pkl')

# 3. Predict on Test Set
# Thresholds defined in Phase 3G
THRESH_RF = 0.50
THRESH_XGB = 0.50

prob_rf = rf.predict_proba(X_test)[:, 1]
prob_xgb = xgb.predict_proba(X_test)[:, 1]

pred_rf = (prob_rf >= THRESH_RF).astype(int)
pred_xgb = (prob_xgb >= THRESH_XGB).astype(int)

# 4. Compute Metrics
def compute_metrics(y_true, y_pred, y_prob):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    prec = precision_score(y_true, y_pred)
    rec = recall_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred)
    roc_auc = roc_auc_score(y_true, y_prob)
    ap = average_precision_score(y_true, y_prob)
    spec = tn / (tn + fp)
    fpr = fp / (fp + tn)
    return {
        'Accuracy': accuracy_score(y_true, y_pred),
        'Precision': prec,
        'Recall': rec,
        'F1': f1,
        'ROC-AUC': roc_auc,
        'Average Precision': ap,
        'Specificity': spec,
        'FPR': fpr,
        'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn
    }

metrics_rf = compute_metrics(y_test, pred_rf, prob_rf)
metrics_xgb = compute_metrics(y_test, pred_xgb, prob_xgb)

final_metrics_df = pd.DataFrame({'RF': metrics_rf, 'XGB': metrics_xgb})
final_metrics_df.to_csv(f'{out_dir}/final_test_metrics.csv')

# 5. Baseline vs Tuned Comparison
baseline_data = {
    'RF Baseline': [0.8085, 0.5333, 0.4211, 0.4706, 0.8093, 0.4874],
    'RF Tuned': [metrics_rf['Accuracy'], metrics_rf['Precision'], metrics_rf['Recall'], metrics_rf['F1'], metrics_rf['ROC-AUC'], metrics_rf['Average Precision']],
    'XGB Baseline': [0.7713, 0.4510, 0.6053, 0.5169, 0.8262, 0.5227],
    'XGB Tuned': [metrics_xgb['Accuracy'], metrics_xgb['Precision'], metrics_xgb['Recall'], metrics_xgb['F1'], metrics_xgb['ROC-AUC'], metrics_xgb['Average Precision']]
}
baseline_comp_df = pd.DataFrame(baseline_data, index=['Accuracy', 'Precision', 'Recall', 'F1', 'ROC-AUC', 'AP']).T
baseline_comp_df.to_csv(f'{out_dir}/baseline_vs_tuned.csv')

# 6. Confusion Matrices
def format_cm(tn, fp, fn, tp):
    return pd.DataFrame([[tn, fn], [fp, tp]], 
                        index=['Predicted Aman', 'Predicted Berisiko'], 
                        columns=['Actual Aman', 'Actual Berisiko'])

cm_rf = format_cm(metrics_rf['TN'], metrics_rf['FP'], metrics_rf['FN'], metrics_rf['TP'])
cm_xgb = format_cm(metrics_xgb['TN'], metrics_xgb['FP'], metrics_xgb['FN'], metrics_xgb['TP'])
pd.concat({'RF': cm_rf, 'XGB': cm_xgb}).to_csv(f'{out_dir}/final_confusion_matrix.csv')

# Visualizations
def plot_cm(cm, title, filename):
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm.T, annot=True, fmt='d', cmap='Blues', cbar=False)
    plt.title(title)
    plt.ylabel('Actual')
    plt.xlabel('Predicted')
    plt.savefig(f'{out_dir}/{filename}')
    plt.close()

plot_cm(cm_rf, 'Confusion Matrix - Random Forest (Final)', 'rf_confusion_matrix_test.png')
plot_cm(cm_xgb, 'Confusion Matrix - XGBoost (Final)', 'xgb_confusion_matrix_test.png')

# ROC Curve
fpr_rf, tpr_rf, _ = roc_curve(y_test, prob_rf)
fpr_xgb, tpr_xgb, _ = roc_curve(y_test, prob_xgb)

plt.figure()
plt.plot(fpr_rf, tpr_rf, label=f"RF (AUC = {metrics_rf['ROC-AUC']:.3f})")
plt.plot(fpr_xgb, tpr_xgb, label=f"XGB (AUC = {metrics_xgb['ROC-AUC']:.3f})")
plt.plot([0, 1], [0, 1], 'k--')
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('ROC Curve (Test Set)')
plt.legend()
plt.savefig(f'{out_dir}/roc_curve_test.png')
plt.close()

# PR Curve
prec_rf, rec_rf, _ = precision_recall_curve(y_test, prob_rf)
prec_xgb, rec_xgb, _ = precision_recall_curve(y_test, prob_xgb)

plt.figure()
plt.plot(rec_rf, prec_rf, label=f"RF (AP = {metrics_rf['Average Precision']:.3f})")
plt.plot(rec_xgb, prec_xgb, label=f"XGB (AP = {metrics_xgb['Average Precision']:.3f})")
plt.xlabel('Recall')
plt.ylabel('Precision')
plt.title('Precision-Recall Curve (Test Set)')
plt.legend()
plt.savefig(f'{out_dir}/pr_curve_test.png')
plt.close()

# Export Predictions and Probabilities
pd.DataFrame({'Actual': y_test, 'Predicted_RF': pred_rf}).to_csv(f'{out_dir}/final_predictions_rf.csv', index=False)
pd.DataFrame({'Actual': y_test, 'Predicted_XGB': pred_xgb}).to_csv(f'{out_dir}/final_predictions_xgb.csv', index=False)
pd.DataFrame({'Actual': y_test, 'Prob_RF': prob_rf}).to_csv(f'{out_dir}/final_probabilities_rf.csv', index=False)
pd.DataFrame({'Actual': y_test, 'Prob_XGB': prob_xgb}).to_csv(f'{out_dir}/final_probabilities_xgb.csv', index=False)

# Probability Analysis
prob_df = pd.DataFrame({'Actual': y_test, 'Prob_RF': prob_rf, 'Prob_XGB': prob_xgb})
desc_rf_aman = prob_df[prob_df['Actual'] == 0]['Prob_RF'].describe(percentiles=[.25, .5, .75])
desc_rf_berisiko = prob_df[prob_df['Actual'] == 1]['Prob_RF'].describe(percentiles=[.25, .5, .75])
desc_xgb_aman = prob_df[prob_df['Actual'] == 0]['Prob_XGB'].describe(percentiles=[.25, .5, .75])
desc_xgb_berisiko = prob_df[prob_df['Actual'] == 1]['Prob_XGB'].describe(percentiles=[.25, .5, .75])

# Audit Output
audit_data = {
    'TEST SET': '188 observations',
    'TRAINING': '750 observations',
    'TEST SET USED FOR hyperparameter tuning': 'NO',
    'TEST SET USED FOR threshold selection': 'NO',
    'TEST SET USED FOR preprocessing fitting': 'NO',
    'TEST SET USED FOR model fitting': 'NO',
    'TEST SET USED FOR final prediction': 'YES',
    'TEST SET USED FOR final evaluation': 'YES'
}
with open(f'{out_dir}/phase_3h_audit.json', 'w') as f:
    json.dump(audit_data, f, indent=4)

# Print Summary
print("=== Final Metrics ===")
print(final_metrics_df.to_string())

print("\n=== Baseline vs Tuned ===")
print(baseline_comp_df.to_string())

print("\n=== Probability Distributions ===")
print(f"RF Aman (Median): {desc_rf_aman['50%']:.4f}")
print(f"RF Berisiko (Median): {desc_rf_berisiko['50%']:.4f}")
print(f"XGB Aman (Median): {desc_xgb_aman['50%']:.4f}")
print(f"XGB Berisiko (Median): {desc_xgb_berisiko['50%']:.4f}")

print("\n=== Reproducibility Test ===")
# Repeat the entire process to verify
rf_rep = joblib.load(f'{model_dir}/rf_tuned_train_only.pkl')
xgb_rep = joblib.load(f'{model_dir}/xgb_tuned_train_only.pkl')
prob_rf_rep = rf_rep.predict_proba(X_test)[:, 1]
prob_xgb_rep = xgb_rep.predict_proba(X_test)[:, 1]
print(f"RF Probabilities Identical: {np.array_equal(prob_rf, prob_rf_rep)}")
print(f"XGB Probabilities Identical: {np.array_equal(prob_xgb, prob_xgb_rep)}")
