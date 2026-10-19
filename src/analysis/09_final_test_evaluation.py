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
import sys
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_3h'
os.makedirs(out_dir, exist_ok=True)

# 1. Dataset & Split (Frozen Test Set)
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()

# Consistent type casting
X["Wilayah"] = X["Wilayah"].apply(lambda x: str(int(x)) if isinstance(x, float) and pd.notna(x) else (str(x) if pd.notna(x) else 'Unknown'))
X["Gender"] = X["Gender"].fillna('Unknown').astype(str)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

assert len(X_test) == 187
assert len(y_test) == 187

# 2. Preprocessing & Load Final Models
preprocessor = joblib.load(f'{model_dir}/preprocessor.pkl')
X_test_processed = preprocessor.transform(X_test)

rf = joblib.load(f'{model_dir}/rf_final.pkl')
xgb = joblib.load(f'{model_dir}/xgb_final.pkl')

with open(f'{model_dir}/final_thresholds.json', 'r') as f:
    thresholds = json.load(f)

THRESH_RF = thresholds['RF']
THRESH_XGB = thresholds['XGB']

# 3. Predict on Test Set
prob_rf = rf.predict_proba(X_test_processed)[:, 1]
prob_xgb = xgb.predict_proba(X_test_processed)[:, 1]

pred_rf = (prob_rf >= THRESH_RF).astype(int)
pred_xgb = (prob_xgb >= THRESH_XGB).astype(int)

# 4. Compute Metrics
def compute_metrics(y_true, y_pred, y_prob):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    roc_auc = roc_auc_score(y_true, y_prob)
    ap = average_precision_score(y_true, y_prob)
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
    return {
        'Accuracy': round(accuracy_score(y_true, y_pred), 4),
        'Precision': round(prec, 4),
        'Recall': round(rec, 4),
        'F1': round(f1, 4),
        'ROC-AUC': round(roc_auc, 4),
        'Average Precision': round(ap, 4),
        'Specificity': round(spec, 4),
        'FPR': round(fpr, 4),
        'TP': int(tp), 'FP': int(fp), 'FN': int(fn), 'TN': int(tn)
    }

metrics_rf = compute_metrics(y_test, pred_rf, prob_rf)
metrics_xgb = compute_metrics(y_test, pred_xgb, prob_xgb)

final_metrics_df = pd.DataFrame({'RF': metrics_rf, 'XGB': metrics_xgb})
final_metrics_df.to_csv(f'{out_dir}/final_test_metrics.csv')

# 5. Baseline vs Tuned Comparison
baseline_df = pd.read_csv('outputs/modeling/phase_3e/baseline_metrics.csv', index_col=0)
baseline_comp_data = {
    'RF Baseline': [
        round(baseline_df.loc['Accuracy', 'RF'], 4),
        round(baseline_df.loc['Precision', 'RF'], 4),
        round(baseline_df.loc['Recall', 'RF'], 4),
        round(baseline_df.loc['F1-score', 'RF'], 4),
        round(baseline_df.loc['ROC-AUC', 'RF'], 4)
    ],
    'RF Final (Tuned)': [
        metrics_rf['Accuracy'], metrics_rf['Precision'],
        metrics_rf['Recall'], metrics_rf['F1'], metrics_rf['ROC-AUC']
    ],
    'XGB Baseline': [
        round(baseline_df.loc['Accuracy', 'XGB'], 4),
        round(baseline_df.loc['Precision', 'XGB'], 4),
        round(baseline_df.loc['Recall', 'XGB'], 4),
        round(baseline_df.loc['F1-score', 'XGB'], 4),
        round(baseline_df.loc['ROC-AUC', 'XGB'], 4)
    ],
    'XGB Final (Tuned)': [
        metrics_xgb['Accuracy'], metrics_xgb['Precision'],
        metrics_xgb['Recall'], metrics_xgb['F1'], metrics_xgb['ROC-AUC']
    ]
}
baseline_comp_df = pd.DataFrame(baseline_comp_data, index=['Accuracy', 'Precision', 'Recall', 'F1', 'ROC-AUC']).T
baseline_comp_df.to_csv(f'{out_dir}/baseline_vs_tuned.csv')

# 6. Confusion Matrices
def format_cm(tn, fp, fn, tp):
    return pd.DataFrame([[tn, fp], [fn, tp]], 
                        index=['Actual Aman', 'Actual Berisiko'], 
                        columns=['Predicted Aman', 'Predicted Berisiko'])

cm_rf = format_cm(metrics_rf['TN'], metrics_rf['FP'], metrics_rf['FN'], metrics_rf['TP'])
cm_xgb = format_cm(metrics_xgb['TN'], metrics_xgb['FP'], metrics_xgb['FN'], metrics_xgb['TP'])
pd.concat({'RF': cm_rf, 'XGB': cm_xgb}).to_csv(f'{out_dir}/final_confusion_matrix.csv')

# Visualizations
def plot_cm(cm, title, filename):
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False)
    plt.title(title)
    plt.ylabel('Actual')
    plt.xlabel('Predicted')
    plt.tight_layout()
    plt.savefig(f'{out_dir}/{filename}', dpi=300)
    plt.close()

plot_cm(cm_rf, f'Confusion Matrix - Random Forest (Cutoff {THRESH_RF})', 'rf_confusion_matrix_test.png')
plot_cm(cm_xgb, f'Confusion Matrix - XGBoost (Cutoff {THRESH_XGB})', 'xgb_confusion_matrix_test.png')

# ROC Curve
fpr_rf, tpr_rf, _ = roc_curve(y_test, prob_rf)
fpr_xgb, tpr_xgb, _ = roc_curve(y_test, prob_xgb)

plt.figure(figsize=(7, 6))
plt.plot(fpr_rf, tpr_rf, label=f"RF (AUC = {metrics_rf['ROC-AUC']:.3f})")
plt.plot(fpr_xgb, tpr_xgb, label=f"XGB (AUC = {metrics_xgb['ROC-AUC']:.3f})")
plt.plot([0, 1], [0, 1], 'k--', alpha=0.7)
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('ROC Curve (Frozen Test Set, N=187)')
plt.legend()
plt.tight_layout()
plt.savefig(f'{out_dir}/roc_curve_test.png', dpi=300)
plt.close()

# PR Curve
prec_rf_curve, rec_rf_curve, _ = precision_recall_curve(y_test, prob_rf)
prec_xgb_curve, rec_xgb_curve, _ = precision_recall_curve(y_test, prob_xgb)

plt.figure(figsize=(7, 6))
plt.plot(rec_rf_curve, prec_rf_curve, label=f"RF (AP = {metrics_rf['Average Precision']:.3f})")
plt.plot(rec_xgb_curve, prec_xgb_curve, label=f"XGB (AP = {metrics_xgb['Average Precision']:.3f})")
plt.xlabel('Recall')
plt.ylabel('Precision')
plt.title('Precision-Recall Curve (Frozen Test Set, N=187)')
plt.legend()
plt.tight_layout()
plt.savefig(f'{out_dir}/pr_curve_test.png', dpi=300)
plt.close()

# Export Predictions and Probabilities
pd.DataFrame({'Actual': y_test.values, 'Predicted_RF': pred_rf}).to_csv(f'{out_dir}/final_predictions_rf.csv', index=False)
pd.DataFrame({'Actual': y_test.values, 'Predicted_XGB': pred_xgb}).to_csv(f'{out_dir}/final_predictions_xgb.csv', index=False)
pd.DataFrame({'Actual': y_test.values, 'Prob_RF': prob_rf}).to_csv(f'{out_dir}/final_probabilities_rf.csv', index=False)
pd.DataFrame({'Actual': y_test.values, 'Prob_XGB': prob_xgb}).to_csv(f'{out_dir}/final_probabilities_xgb.csv', index=False)

# Audit Output
audit_data = {
    'TEST SET': '187 observations (151 Aman, 36 Berisiko)',
    'TRAINING SET': '748 observations (602 Aman, 146 Berisiko)',
    'FEATURES COUNT': len(FEATURES),
    'RF THRESHOLD': THRESH_RF,
    'XGB THRESHOLD': THRESH_XGB,
    'TEST SET USED FOR hyperparameter tuning': 'NO',
    'TEST SET USED FOR threshold selection': 'NO',
    'TEST SET USED FOR preprocessing fitting': 'NO',
    'TEST SET USED FOR model fitting': 'NO',
    'TEST SET USED FOR final prediction': 'YES',
    'TEST SET USED FOR final evaluation': 'YES'
}
with open(f'{out_dir}/phase_3h_audit.json', 'w') as f:
    json.dump(audit_data, f, indent=4)

print("=== Final Test Metrics ===")
print(final_metrics_df)
print("\n=== Baseline vs Tuned ===")
print(baseline_comp_df)

# Reproducibility Test
rf_rep = joblib.load(f'{model_dir}/rf_final.pkl')
xgb_rep = joblib.load(f'{model_dir}/xgb_final.pkl')
prob_rf_rep = rf_rep.predict_proba(X_test_processed)[:, 1]
prob_xgb_rep = xgb_rep.predict_proba(X_test_processed)[:, 1]
print(f"\nRF Probabilities Identical: {np.array_equal(prob_rf, prob_rf_rep)}")
print(f"XGB Probabilities Identical: {np.array_equal(prob_xgb, prob_xgb_rep)}")
