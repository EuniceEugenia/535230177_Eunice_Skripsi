import pandas as pd
import numpy as np
import os
import json
import joblib
import shap
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_3i'
os.makedirs(out_dir, exist_ok=True)

# 1. Dataset & Setup
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].astype(object)
IDs = df['Nomor'].copy()

X_train, X_test, y_train, y_test, id_train, id_test = train_test_split(
    X, y, IDs, test_size=0.2, stratify=y, random_state=42
)

# 2. Model Provenance Audit
rf_pipe = joblib.load(f'{model_dir}/rf_tuned_train_only.pkl')
xgb_pipe = joblib.load(f'{model_dir}/xgb_tuned_train_only.pkl')

rf_model = rf_pipe.named_steps['model']
xgb_model = xgb_pipe.named_steps['model']
preprocessor = rf_pipe.named_steps['preprocessor']

rf_params = rf_model.get_params()
xgb_params = xgb_model.get_params()

audit_rf_params = (
    rf_params['n_estimators'] == 300 and
    rf_params['max_depth'] == 5 and
    rf_params['min_samples_leaf'] == 4 and
    rf_params['min_samples_split'] == 2 and
    rf_params['max_features'] is None and
    rf_params['class_weight'] == 'balanced' and
    rf_params['random_state'] == 42
)

audit_xgb_params = (
    xgb_params['n_estimators'] == 50 and
    xgb_params['max_depth'] == 4 and
    xgb_params['learning_rate'] == 0.01 and
    xgb_params['colsample_bytree'] == 0.9 and
    xgb_params['subsample'] == 0.9 and
    abs(xgb_params['scale_pos_weight'] - 3.90196) < 0.001 and
    xgb_params['random_state'] == 42
)

X_train_processed = preprocessor.transform(X_train)
feature_names = list(preprocessor.get_feature_names_out())
clean_feature_names = [f.replace('categorical__', '').replace('numerical__', '') for f in feature_names]

audit_features = (
    "Nomor" not in clean_feature_names and
    "Total_Hadir_2026" not in clean_feature_names and
    "Risiko_Turun" not in clean_feature_names and
    len(clean_feature_names) == 18
)

provenance_status = "PASS" if audit_rf_params and audit_xgb_params and audit_features else "REVIEW REQUIRED"
provenance_audit = {
    'RF Parameters Check': bool(audit_rf_params),
    'XGB Parameters Check': bool(audit_xgb_params),
    'Feature Scope Check': bool(audit_features),
    'Total Features': len(clean_feature_names),
    'Provenance Status': provenance_status
}
with open(f'{out_dir}/provenance_audit.json', 'w') as f:
    json.dump(provenance_audit, f, indent=4)

if provenance_status != "PASS":
    print("PROVENANCE AUDIT FAILED. STOPPING SHAP ANALYSIS.")
    exit(1)

# 3. SHAP EXPLAINABILITY
print("Starting SHAP Explainer...")
X_train_df = pd.DataFrame(X_train_processed, columns=clean_feature_names, index=X_train.index)

# Note: TreeExplainer for RF needs to output probability if we want probability space, 
# but usually it outputs raw margin. For XGB, we use TreeExplainer.
explainer_rf = shap.TreeExplainer(rf_model)
shap_values_rf_obj = explainer_rf(X_train_df)
# For Random Forest, shap_values_rf_obj.values has shape (N, Features, Classes)
# We want the values for class 1 (Berisiko)
if len(shap_values_rf_obj.values.shape) == 3:
    shap_values_rf = shap_values_rf_obj.values[:, :, 1]
else:
    shap_values_rf = shap_values_rf_obj.values

# Patch builtins.float to bypass SHAP XGBoost [5E-1] bug
import builtins
_original_float = builtins.float
def _patched_float(v):
    if isinstance(v, str) and v in ('[5E-1]', '[5e-1]'):
        return _original_float(0.5)
    return _original_float(v)
builtins.float = _patched_float

explainer_xgb = shap.TreeExplainer(xgb_model)
builtins.float = _original_float
shap_values_xgb_obj = explainer_xgb(X_train_df)
shap_values_xgb = shap_values_xgb_obj.values

# Global SHAP
plt.figure()
shap.summary_plot(shap_values_rf, X_train_df, plot_type="bar", show=False)
plt.title("RF SHAP Feature Importance")
plt.savefig(f'{out_dir}/shap_rf_bar.png', bbox_inches='tight')
plt.close()

plt.figure()
shap.summary_plot(shap_values_xgb, X_train_df, plot_type="bar", show=False)
plt.title("XGB SHAP Feature Importance")
plt.savefig(f'{out_dir}/shap_xgb_bar.png', bbox_inches='tight')
plt.close()

plt.figure()
shap.summary_plot(shap_values_rf, X_train_df, show=False)
plt.title("RF SHAP Summary (Beeswarm)")
plt.savefig(f'{out_dir}/shap_rf_beeswarm.png', bbox_inches='tight')
plt.close()

plt.figure()
shap.summary_plot(shap_values_xgb, X_train_df, show=False)
plt.title("XGB SHAP Summary (Beeswarm)")
plt.savefig(f'{out_dir}/shap_xgb_beeswarm.png', bbox_inches='tight')
plt.close()

# Export Mean Absolute SHAP
rf_mean_shap = pd.DataFrame({
    'Feature': clean_feature_names,
    'Mean_Abs_SHAP': np.abs(shap_values_rf).mean(axis=0)
}).sort_values('Mean_Abs_SHAP', ascending=False)
rf_mean_shap.to_csv(f'{out_dir}/shap_global_rf.csv', index=False)

xgb_mean_shap = pd.DataFrame({
    'Feature': clean_feature_names,
    'Mean_Abs_SHAP': np.abs(shap_values_xgb).mean(axis=0)
}).sort_values('Mean_Abs_SHAP', ascending=False)
xgb_mean_shap.to_csv(f'{out_dir}/shap_global_xgb.csv', index=False)

# 4. Local SHAP
# Find TP, TN, FN, FP on Train Data
y_train_pred_rf = (rf_pipe.predict_proba(X_train)[:, 1] >= 0.5).astype(int)
y_train_prob_rf = rf_pipe.predict_proba(X_train)[:, 1]

eval_df = pd.DataFrame({
    'Nomor': id_train,
    'Actual': y_train,
    'Predicted_RF': y_train_pred_rf,
    'Prob_RF': y_train_prob_rf
})

tp_idx = eval_df[(eval_df['Actual'] == 1) & (eval_df['Predicted_RF'] == 1)].index
tn_idx = eval_df[(eval_df['Actual'] == 0) & (eval_df['Predicted_RF'] == 0)].index
fn_idx = eval_df[(eval_df['Actual'] == 1) & (eval_df['Predicted_RF'] == 0)].index
fp_idx = eval_df[(eval_df['Actual'] == 0) & (eval_df['Predicted_RF'] == 1)].index

examples_to_extract = []
if len(tp_idx) > 0: examples_to_extract.append(('True Positive', tp_idx[0]))
if len(tn_idx) > 0: examples_to_extract.append(('True Negative', tn_idx[0]))
if len(fn_idx) > 0: examples_to_extract.append(('False Negative', fn_idx[0]))
if len(fp_idx) > 0: examples_to_extract.append(('False Positive', fp_idx[0]))

local_records = []
for label, idx in examples_to_extract:
    row_pos = X_train_df.index.get_loc(idx)
    # RF
    rf_vals = shap_values_rf[row_pos]
    top_rf_idx = np.argsort(np.abs(rf_vals))[-3:][::-1]
    top_rf_features = [clean_feature_names[i] for i in top_rf_idx]
    top_rf_shaps = [rf_vals[i] for i in top_rf_idx]
    
    # XGB
    xgb_vals = shap_values_xgb[row_pos]
    top_xgb_idx = np.argsort(np.abs(xgb_vals))[-3:][::-1]
    top_xgb_features = [clean_feature_names[i] for i in top_xgb_idx]
    top_xgb_shaps = [xgb_vals[i] for i in top_xgb_idx]
    
    local_records.append({
        'Case': label,
        'Nomor': id_train.loc[idx],
        'Actual': y_train.loc[idx],
        'Prob_RF': y_train_prob_rf[row_pos],
        'Top1_RF_Feature': top_rf_features[0], 'Top1_RF_SHAP': top_rf_shaps[0],
        'Top2_RF_Feature': top_rf_features[1], 'Top2_RF_SHAP': top_rf_shaps[1],
        'Top3_RF_Feature': top_rf_features[2], 'Top3_RF_SHAP': top_rf_shaps[2],
        'Top1_XGB_Feature': top_xgb_features[0], 'Top1_XGB_SHAP': top_xgb_shaps[0],
        'Top2_XGB_Feature': top_xgb_features[1], 'Top2_XGB_SHAP': top_xgb_shaps[1],
        'Top3_XGB_Feature': top_xgb_features[2], 'Top3_XGB_SHAP': top_xgb_shaps[2]
    })
    
pd.DataFrame(local_records).to_csv(f'{out_dir}/shap_local_examples.csv', index=False)

print("=== Provenance Audit ===")
for k, v in provenance_audit.items():
    print(f"{k}: {v}")

print("\n=== SHAP Analysis Complete ===")
print("Generated Top Features RF:")
print(rf_mean_shap.head(5).to_string(index=False))
print("\nGenerated Top Features XGB:")
print(xgb_mean_shap.head(5).to_string(index=False))
