import pandas as pd
import numpy as np
import os
from sklearn.model_selection import train_test_split

# Create output dir
os.makedirs('outputs/audit/phase_3c1_contamination', exist_ok=True)

# Load dataset
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
X_dummy = df.drop(columns=['Risiko_Turun'])
y = df['Risiko_Turun']

# Recalculate class distribution for audit (80% train, 20% test, stratified)
X_train, X_test, y_train, y_test = train_test_split(X_dummy, y, test_size=0.2, stratify=y, random_state=42)

pop_aman = (y == 0).sum()
pop_risiko = (y == 1).sum()
pop_ratio = pop_aman / pop_risiko

train_aman = (y_train == 0).sum()
train_risiko = (y_train == 1).sum()
train_ratio = train_aman / train_risiko

test_aman = (y_test == 0).sum()
test_risiko = (y_test == 1).sum()
test_ratio = test_aman / test_risiko

class_weight_data = [
    {'Set': 'Entire dataset', 'Aman (0)': pop_aman, 'Berisiko (1)': pop_risiko, 'Ratio (Neg/Pos)': pop_ratio},
    {'Set': 'Training set (80%)', 'Aman (0)': train_aman, 'Berisiko (1)': train_risiko, 'Ratio (Neg/Pos)': train_ratio},
    {'Set': 'Test set (20%)', 'Aman (0)': test_aman, 'Berisiko (1)': test_risiko, 'Ratio (Neg/Pos)': test_ratio}
]
cw_df = pd.DataFrame(class_weight_data)
cw_df.to_csv('outputs/audit/phase_3c1_contamination/class_weight_audit.csv', index=False)

contamination_data = [
    {'Issue': 'Train-test split', 'Status': 'PASS', 'Evidence': 'stratify=y and random_state=42 consistently used. test_size=0.2.', 'Required Action': 'Keep consistent in new pipeline'},
    {'Issue': 'OHE (One-Hot Encoding)', 'Status': 'WARNING', 'Evidence': 'pd.get_dummies applied on full dataset before train_test_split (Line 387 in 04_ModelTraining)', 'Required Action': 'Move to scikit-learn Pipeline after split'},
    {'Issue': 'Imputation', 'Status': 'PASS', 'Evidence': 'No imputation used in old pipeline. Needs handling for missing Wilayah.', 'Required Action': 'Add SimpleImputer (constant="Unknown") inside Pipeline'},
    {'Issue': 'Scaling', 'Status': 'PASS', 'Evidence': 'No scaling detected (acceptable for Tree models).', 'Required Action': 'None'},
    {'Issue': 'RF class weight', 'Status': 'PASS', 'Evidence': 'class_weight="balanced" used, which scales safely per batch.', 'Required Action': 'Retain'},
    {'Issue': 'XGB scale_pos_weight', 'Status': 'PASS', 'Evidence': 'Explicitly computed from y_train (Line 517 in 04_ModelTraining)', 'Required Action': 'Retain dynamic calculation from y_train'},
    {'Issue': 'Resampling', 'Status': 'PASS', 'Evidence': 'No SMOTE or oversampling detected in old pipeline.', 'Required Action': 'If using SMOTE later, ensure it is applied only to training data'},
    {'Issue': 'Feature selection', 'Status': 'PASS', 'Evidence': 'Not detected.', 'Required Action': 'None'},
    {'Issue': 'Hyperparameter tuning', 'Status': 'PASS', 'Evidence': 'No tuning loop detected that reuses test set.', 'Required Action': 'Use GridSearchCV/RandomizedSearchCV with train CV only if needed'},
    {'Issue': 'Threshold selection', 'Status': 'PASS', 'Evidence': 'Standard 0.5 used (predict()). No test-set optimization.', 'Required Action': 'None'},
    {'Issue': 'Test-set reuse', 'Status': 'PASS', 'Evidence': 'No iterative evaluation found.', 'Required Action': 'Keep test set strictly for final eval'},
    {'Issue': 'Random state', 'Status': 'PASS', 'Evidence': 'RANDOM_STATE=42 used globally.', 'Required Action': 'Retain for reproducibility'}
]
cont_df = pd.DataFrame(contamination_data)
cont_df.to_csv('outputs/audit/phase_3c1_contamination/contamination_audit.csv', index=False)

print("=== Class Weight Audit ===")
print(cw_df.to_string())
print("\n=== Contamination Audit ===")
print(cont_df[['Issue', 'Status']].to_string())
