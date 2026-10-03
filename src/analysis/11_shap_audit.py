import pandas as pd
import numpy as np
import os
import joblib
import shap
import xgboost

# Load artifacts
out_dir = 'outputs/dashboard'
model_dir = 'outputs/models'

rf = joblib.load(f'{model_dir}/rf_final.pkl')
xgb = joblib.load(f'{model_dir}/xgb_final.pkl')

explainer_rf = joblib.load(f'{out_dir}/explainer_rf.pkl')
explainer_xgb = joblib.load(f'{out_dir}/explainer_xgb.pkl')

shap_values_rf = joblib.load(f'{out_dir}/shap_values_rf.pkl')
shap_values_xgb = joblib.load(f'{out_dir}/shap_values_xgb.pkl')
X_processed = joblib.load(f'{out_dir}/X_processed.pkl')
feature_names = joblib.load(f'{out_dir}/feature_names.pkl')

df_dash = pd.read_csv(f'{out_dir}/dashboard_data.csv')
df_dash_idx = df_dash.set_index('Nomor')

# Raw original dataset for index mapping
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df_idx = df.set_index('Nomor')
# Note: X_processed rows align with df

# Test IDs
test_ids = [111, 144, 145]

print(f"XGBoost Version: {xgboost.__version__}")
print(f"SHAP Version: {shap.__version__}")

print("\n--- 3. SHAP Additivity / Integrity Check ---")

for tid in test_ids:
    row_idx = df[df['Nomor'] == tid].index[0]
    
    # RF Check
    rf_base = explainer_rf.expected_value
    # For binary classification in older shap, expected_value might be an array
    if isinstance(rf_base, np.ndarray) or isinstance(rf_base, list):
        rf_base = rf_base[1]
    
    rf_sum_shap = np.sum(shap_values_rf[row_idx])
    rf_total = rf_base + rf_sum_shap
    
    # Note: RF TreeExplainer usually outputs probabilities directly in some versions, or raw frequencies.
    # Let's check rf.predict_proba vs rf_total
    rf_prob = rf.predict_proba(X_processed[row_idx:row_idx+1])[0, 1]
    rf_raw = rf_total
    print(f"ID {tid} RF -> Base: {rf_base:.4f} | Sum(SHAP): {rf_sum_shap:.4f} | Base+Sum: {rf_total:.4f} | Predict_Proba: {rf_prob:.4f}")
    
    # XGB Check
    xgb_base = explainer_xgb.expected_value
    xgb_sum_shap = np.sum(shap_values_xgb[row_idx])
    xgb_total = xgb_base + xgb_sum_shap
    
    # XGBoost TreeExplainer outputs raw margin (log-odds)
    import math
    def sigmoid(x): return 1 / (1 + math.exp(-x))
    
    xgb_margin = xgb.predict(X_processed[row_idx:row_idx+1], output_margin=True)[0]
    xgb_prob = xgb.predict_proba(X_processed[row_idx:row_idx+1])[0, 1]
    
    print(f"ID {tid} XGB -> Base: {xgb_base:.4f} | Sum(SHAP): {xgb_sum_shap:.4f} | Base+Sum(Margin): {xgb_total:.4f} | Direct Margin: {xgb_margin:.4f} | Sigmoid(Base+Sum): {sigmoid(xgb_total):.4f} | Predict_Proba: {xgb_prob:.4f}")
    
print("\n--- 4. Global SHAP Check ---")
print("SHAP RF Shape:", shap_values_rf.shape)
print("SHAP XGB Shape:", shap_values_xgb.shape)
print("X_processed Shape:", X_processed.shape)
print("Feature Names:", list(feature_names))
print("Any NaN in RF SHAP:", np.isnan(shap_values_rf).any())
print("Any NaN in XGB SHAP:", np.isnan(shap_values_xgb).any())

print("\n--- 6. Dashboard Consistency Check ---")
for tid in test_ids:
    row_idx = df[df['Nomor'] == tid].index[0]
    dash_rf_prob = df_dash_idx.loc[tid, 'RF_Prob']
    dash_xgb_prob = df_dash_idx.loc[tid, 'XGB_Prob']
    
    model_rf_prob = rf.predict_proba(X_processed[row_idx:row_idx+1])[0, 1]
    model_xgb_prob = xgb.predict_proba(X_processed[row_idx:row_idx+1])[0, 1]
    
    print(f"ID {tid} -> Dash RF Prob: {dash_rf_prob:.4f} | Model RF Prob: {model_rf_prob:.4f}")
    print(f"ID {tid} -> Dash XGB Prob: {dash_xgb_prob:.4f} | Model XGB Prob: {model_xgb_prob:.4f}")

