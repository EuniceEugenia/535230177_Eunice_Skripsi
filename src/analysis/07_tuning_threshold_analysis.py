import pandas as pd
import numpy as np
import os
import json
import joblib
from sklearn.model_selection import train_test_split, StratifiedKFold, RandomizedSearchCV, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import make_scorer, f1_score, precision_score, recall_score, confusion_matrix

# Directories
model_dir = 'outputs/models'
out_dir = 'outputs/modeling/phase_3g'
os.makedirs(out_dir, exist_ok=True)

# 1. Dataset & Split
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025"]
TARGET = "Risiko_Turun"
X = df[FEATURES].copy()
y = df[TARGET].copy()
X["Wilayah"] = X["Wilayah"].astype(object)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# Audit Test Set Lock
X_test_len_start = len(X_test)
X_test_hash_start = hash(X_test.to_string())

# Preprocessor
categorical_features = ["Gender", "Wilayah"]
numerical_features = ["Total_Hadir_2024", "Total_Hadir_2025"]

categorical_pipeline = Pipeline(steps=[
    ('imputer', SimpleImputer(strategy='constant', fill_value='Unknown')),
    ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
])
preprocessor = ColumnTransformer(
    transformers=[
        ('categorical', categorical_pipeline, categorical_features),
        ('numerical', 'passthrough', numerical_features)
    ]
)

# 2. Hyperparameter Search Space
param_distributions_rf = {
    "model__n_estimators": [100, 200, 300],
    "model__max_depth": [None, 5, 10, 15, 20],
    "model__min_samples_split": [2, 5, 10],
    "model__min_samples_leaf": [1, 2, 4],
    "model__max_features": ["sqrt", "log2", None]
}

scale_pos_weight_val = (y_train == 0).sum() / (y_train == 1).sum()
param_distributions_xgb = {
    "model__n_estimators": [50, 100, 200, 300],
    "model__max_depth": [3, 4, 5, 6],
    "model__learning_rate": [0.01, 0.05, 0.1, 0.2],
    "model__subsample": [0.7, 0.8, 0.9, 1.0],
    "model__colsample_bytree": [0.7, 0.8, 0.9, 1.0]
}

rf_base = RandomForestClassifier(class_weight="balanced", random_state=42)
xgb_base = XGBClassifier(scale_pos_weight=scale_pos_weight_val, random_state=42, eval_metric="logloss")

pipe_rf = Pipeline([('preprocessor', preprocessor), ('model', rf_base)])
pipe_xgb = Pipeline([('preprocessor', preprocessor), ('model', xgb_base)])

# CV Strategy
cv_strategy = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
f1_scorer = make_scorer(f1_score, pos_label=1)

# Tuning RF
print("Tuning RF...")
rs_rf = RandomizedSearchCV(
    pipe_rf, param_distributions_rf, n_iter=30, cv=cv_strategy, 
    scoring=f1_scorer, random_state=42, n_jobs=-1
)
rs_rf.fit(X_train, y_train)
pd.DataFrame(rs_rf.cv_results_).to_csv(f'{out_dir}/rf_cv_results.csv', index=False)
with open(f'{out_dir}/rf_best_params.json', 'w') as f:
    json.dump(rs_rf.best_params_, f, indent=4)

# Tuning XGB
print("Tuning XGB...")
rs_xgb = RandomizedSearchCV(
    pipe_xgb, param_distributions_xgb, n_iter=30, cv=cv_strategy,
    scoring=f1_scorer, random_state=42, n_jobs=-1
)
rs_xgb.fit(X_train, y_train)
pd.DataFrame(rs_xgb.cv_results_).to_csv(f'{out_dir}/xgb_cv_results.csv', index=False)
with open(f'{out_dir}/xgb_best_params.json', 'w') as f:
    json.dump(rs_xgb.best_params_, f, indent=4)

# 3. OOF Prediction & Threshold Analysis
def get_oof_proba(pipeline, X_train, y_train, cv):
    oof_probs = cross_val_predict(pipeline, X_train, y_train, cv=cv, method='predict_proba', n_jobs=-1)[:, 1]
    return oof_probs

print("Generating OOF Predictions...")
best_pipe_rf = rs_rf.best_estimator_
best_pipe_xgb = rs_xgb.best_estimator_

oof_prob_rf = get_oof_proba(best_pipe_rf, X_train, y_train, cv_strategy)
oof_prob_xgb = get_oof_proba(best_pipe_xgb, X_train, y_train, cv_strategy)

pd.DataFrame({'Actual': y_train, 'OOF_Prob_RF': oof_prob_rf}).to_csv(f'{out_dir}/rf_oof_predictions.csv', index=False)
pd.DataFrame({'Actual': y_train, 'OOF_Prob_XGB': oof_prob_xgb}).to_csv(f'{out_dir}/xgb_oof_predictions.csv', index=False)

def analyze_thresholds(y_true, y_prob):
    thresholds = np.arange(0.1, 0.95, 0.05)
    results = []
    for t in thresholds:
        y_pred_t = (y_prob >= t).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred_t).ravel()
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
        fpr = fp / (tn + fp) if (tn + fp) > 0 else 0
        results.append({
            'Threshold': round(t, 2),
            'Precision': precision, 'Recall': recall, 'F1': f1,
            'Specificity': specificity, 'FPR': fpr,
            'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn
        })
    return pd.DataFrame(results)

print("Threshold Analysis...")
thresh_rf = analyze_thresholds(y_train, oof_prob_rf)
thresh_xgb = analyze_thresholds(y_train, oof_prob_xgb)

thresh_rf.to_csv(f'{out_dir}/rf_threshold_analysis.csv', index=False)
thresh_xgb.to_csv(f'{out_dir}/xgb_threshold_analysis.csv', index=False)

# Select best threshold based on OOF F1
best_thresh_rf = thresh_rf.loc[thresh_rf['F1'].idxmax()]
best_thresh_xgb = thresh_xgb.loc[thresh_xgb['F1'].idxmax()]

thresh_rf_summary = pd.DataFrame([best_thresh_rf])
thresh_xgb_summary = pd.DataFrame([best_thresh_xgb])
thresh_rf_summary.to_csv(f'{out_dir}/rf_threshold_summary.csv', index=False)
thresh_xgb_summary.to_csv(f'{out_dir}/xgb_threshold_summary.csv', index=False)

tuning_summary = pd.DataFrame({
    'Model': ['RF', 'XGB'],
    'Best_CV_F1': [rs_rf.best_score_, rs_xgb.best_score_],
    'Candidate_Threshold': [best_thresh_rf['Threshold'], best_thresh_xgb['Threshold']],
    'OOF_F1_at_Threshold': [best_thresh_rf['F1'], best_thresh_xgb['F1']],
    'OOF_Recall_at_Threshold': [best_thresh_rf['Recall'], best_thresh_xgb['Recall']],
    'OOF_TP': [best_thresh_rf['TP'], best_thresh_xgb['TP']],
    'OOF_FP': [best_thresh_rf['FP'], best_thresh_xgb['FP']]
})
tuning_summary.to_csv(f'{out_dir}/tuning_summary.csv', index=False)

# 4. Final Refit on Entire Train Set
print("Refitting final candidate models on entire training set...")
best_pipe_rf.fit(X_train, y_train)
best_pipe_xgb.fit(X_train, y_train)

joblib.dump(best_pipe_rf, f'{model_dir}/rf_tuned_train_only.pkl')
joblib.dump(best_pipe_xgb, f'{model_dir}/xgb_tuned_train_only.pkl')

# Audit Test Set Lock again
X_test_len_end = len(X_test)
X_test_hash_end = hash(X_test.to_string())

test_lock_status = (X_test_len_start == X_test_len_end) and (X_test_hash_start == X_test_hash_end)

audit_data = [
    {'Check': 'Test Set Length Intact', 'Status': test_lock_status},
    {'Check': 'Test Set Unmodified', 'Status': test_lock_status},
    {'Check': 'Test Set Evaluated', 'Status': False}, # We strictly didn't use test set for ANY cv or threshold analysis
]
pd.DataFrame(audit_data).to_csv(f'{out_dir}/phase_3g_audit.csv', index=False)

print("\n=== Phase 3G Tuning Summary ===")
print(tuning_summary.to_string())
print("\n=== Audit ===")
for r in audit_data:
    print(f"{r['Check']}: {r['Status']}")
print(f"TRAIN DATA USED: {len(X_train)} rows")
print(f"TEST DATA USED DURING PHASE 3G: 0 rows")
