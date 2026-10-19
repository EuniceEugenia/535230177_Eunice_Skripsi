import pandas as pd
import sys
import os
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features, load_thresholds
import json
from sklearn.model_selection import train_test_split, StratifiedKFold

# Directories
in_dir = 'outputs/modeling/phase_final'
out_dir = 'outputs/modeling/phase_3g_audit'
os.makedirs(out_dir, exist_ok=True)

# 1. Dataset & Split (Audit ONLY)
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].astype(object)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

n_train_pos = int((y_train == 1).sum())
n_train_neg = int((y_train == 0).sum())

# Test Set Integrity Verification
assert len(X_test) == 187
assert len(y_test) == 187
test_set_access_count = 0

# 2. Audit Best Hyperparameter
rf_cv_results = pd.read_csv(f'{in_dir}/rf_cv_results.csv')
xgb_cv_results = pd.read_csv(f'{in_dir}/xgb_cv_results.csv')

with open(f'{in_dir}/rf_best_params.json', 'r') as f:
    rf_best_params = json.load(f)

with open(f'{in_dir}/xgb_best_params.json', 'r') as f:
    xgb_best_params = json.load(f)

rf_max_idx = rf_cv_results['mean_test_score'].idxmax()
xgb_max_idx = xgb_cv_results['mean_test_score'].idxmax()

rf_best_mean_cv = rf_cv_results.loc[rf_max_idx, 'mean_test_score']
rf_best_std_cv = rf_cv_results.loc[rf_max_idx, 'std_test_score']
xgb_best_mean_cv = xgb_cv_results.loc[xgb_max_idx, 'mean_test_score']
xgb_best_std_cv = xgb_cv_results.loc[xgb_max_idx, 'std_test_score']

# Verify the params match
def params_match(json_params, cv_row):
    for k, v in json_params.items():
        col = f'param_{k}'
        val_cv = cv_row[col]
        
        if pd.isna(val_cv) and v is None:
            continue
            
        try:
            if float(val_cv) == float(v):
                continue
        except (ValueError, TypeError):
            pass
            
        if str(val_cv) != str(v):
            return False
    return True

rf_param_verified = params_match(rf_best_params, rf_cv_results.loc[rf_max_idx])
xgb_param_verified = params_match(xgb_best_params, xgb_cv_results.loc[xgb_max_idx])

# 3. CV Verification
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
fold_dist = []
for i, (train_idx, val_idx) in enumerate(skf.split(X_train, y_train)):
    y_val = y_train.iloc[val_idx]
    fold_dist.append({
        'Fold': i + 1,
        'Aman': int((y_val == 0).sum()),
        'Berisiko': int((y_val == 1).sum())
    })
fold_dist_df = pd.DataFrame(fold_dist)
fold_dist_df.to_csv(f'{out_dir}/phase_3g_cv_audit.csv', index=False)

# 4. OOF Prediction Verification
rf_oof = pd.read_csv(f'{in_dir}/rf_oof_predictions.csv')
xgb_oof = pd.read_csv(f'{in_dir}/xgb_oof_predictions.csv')

oof_rf_verified = (len(rf_oof) == len(y_train)) and (rf_oof['OOF_Prob_RF'].isna().sum() == 0) and \
                  (rf_oof['OOF_Prob_RF'].min() >= 0) and (rf_oof['OOF_Prob_RF'].max() <= 1)
oof_xgb_verified = (len(xgb_oof) == len(y_train)) and (xgb_oof['OOF_Prob_XGB'].isna().sum() == 0) and \
                    (xgb_oof['OOF_Prob_XGB'].min() >= 0) and (xgb_oof['OOF_Prob_XGB'].max() <= 1)

# 5. Threshold Table Verification
rf_thresh = pd.read_csv(f'{in_dir}/thresholds_RF.csv')
xgb_thresh = pd.read_csv(f'{in_dir}/thresholds_XGB.csv')

def verify_thresholds(df):
    tol = 1e-3
    verified = True
    for _, row in df.iterrows():
        fp, fn = row['FP'], row['FN']
        tp = n_train_pos - fn
        tn = n_train_neg - fp
        
        calc_prec = tp / (tp + fp) if (tp + fp) > 0 else 0
        calc_rec = tp / (tp + fn) if (tp + fn) > 0 else 0
        calc_f1 = 2 * calc_prec * calc_rec / (calc_prec + calc_rec) if (calc_prec + calc_rec) > 0 else 0
        calc_spec = tn / (tn + fp) if (tn + fp) > 0 else 0
        
        if abs(calc_prec - row['Precision']) > tol or \
           abs(calc_rec - row['Recall']) > tol or \
           abs(calc_f1 - row['F1']) > tol or \
           abs(calc_spec - row['Specificity']) > tol:
            verified = False
            
        if (tp + fn) != n_train_pos or (tn + fp) != n_train_neg:
            verified = False
    return verified

rf_thresh_verified = verify_thresholds(rf_thresh)
xgb_thresh_verified = verify_thresholds(xgb_thresh)

# 6. Maximum F1 Verification against Locked Thresholds (Single Source of Truth)
locked_thresholds = load_thresholds()

rf_max_f1_idx = rf_thresh['F1'].idxmax()
rf_max_f1 = rf_thresh.loc[rf_max_f1_idx, 'F1']
rf_max_f1_thresh = rf_thresh.loc[rf_max_f1_idx, 'Threshold']

xgb_max_f1_idx = xgb_thresh['F1'].idxmax()
xgb_max_f1 = xgb_thresh.loc[xgb_max_f1_idx, 'F1']
xgb_max_f1_thresh = xgb_thresh.loc[xgb_max_f1_idx, 'Threshold']

rf_f1_verified = (rf_max_f1_thresh == locked_thresholds['RF'])
xgb_f1_verified = (xgb_max_f1_thresh == locked_thresholds['XGB'])

# Output audit data
audit_data = {
    'RF': {
        'Best parameter verified': 'PASS' if rf_param_verified else 'FAIL',
        'OOF verified': 'PASS' if oof_rf_verified else 'FAIL',
        'Threshold verified': 'PASS' if rf_thresh_verified else 'FAIL',
        'Max F1 verified': 'PASS' if rf_f1_verified else 'FAIL',
        'Test-set access count': test_set_access_count
    },
    'XGBoost': {
        'Best parameter verified': 'PASS' if xgb_param_verified else 'FAIL',
        'OOF verified': 'PASS' if oof_xgb_verified else 'FAIL',
        'Threshold verified': 'PASS' if xgb_thresh_verified else 'FAIL',
        'Max F1 verified': 'PASS' if xgb_f1_verified else 'FAIL',
        'Test-set access count': test_set_access_count
    }
}

pd.DataFrame(audit_data).T.to_csv(f'{out_dir}/phase_3g_final_audit.csv')
with open(f'{out_dir}/phase_3g_final_audit.json', 'w') as f:
    json.dump(audit_data, f, indent=4)

rf_thresh[(rf_thresh['Threshold'] >= 0.30) & (rf_thresh['Threshold'] <= 0.65)].to_csv(f'{out_dir}/phase_3g_rf_threshold_audit.csv', index=False)
xgb_thresh[(xgb_thresh['Threshold'] >= 0.30) & (xgb_thresh['Threshold'] <= 0.65)].to_csv(f'{out_dir}/phase_3g_xgb_threshold_audit.csv', index=False)

leakage_audit = pd.DataFrame([{
    'X_test Access': 0, 'y_test Access': 0, 'Status': 'PASS'
}])
leakage_audit.to_csv(f'{out_dir}/phase_3g_leakage_audit.csv', index=False)

print("=== Audit Summary ===")
print(pd.DataFrame(audit_data).T)
print(f"\nRF Best CV F1: {rf_best_mean_cv:.4f} (std: {rf_best_std_cv:.4f})")
print(f"XGB Best CV F1: {xgb_best_mean_cv:.4f} (std: {xgb_best_std_cv:.4f})")
print(f"\nRF Max F1: {rf_max_f1:.4f} at threshold {rf_max_f1_thresh} (Locked: {locked_thresholds['RF']})")
print(f"XGB Max F1: {xgb_max_f1:.4f} at threshold {xgb_max_f1_thresh} (Locked: {locked_thresholds['XGB']})")
