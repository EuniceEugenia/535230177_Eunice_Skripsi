import pandas as pd
import numpy as np
import os

# Create output dir
os.makedirs('outputs/audit/phase_3c_feature_lock', exist_ok=True)

# Load dataset
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')

# 1. Dataset validation
total_rows = len(df)
total_cols = len(df.columns)
cols = list(df.columns)
missing = df.isna().sum().to_dict()
duplicate_nomor = df['Nomor'].duplicated().sum()
unique_nomor = df['Nomor'].nunique()
target_dist = df['Risiko_Turun'].value_counts().to_dict()

# 2. Feature Inventory / Final Feature Lock Table
lock_table = pd.DataFrame([
    {'Column': 'Nomor', 'Final Role': 'Identifier / Primary Key', 'Model Input?': 'NO', 'Status': 'LOCKED', 'Reason': 'ID bukan karakteristik perilaku jemaat'},
    {'Column': 'Gender', 'Final Role': 'Candidate Feature', 'Model Input?': 'YES', 'Status': 'LOCKED', 'Reason': 'Demographic attribute available before prediction'},
    {'Column': 'Wilayah', 'Final Role': 'Candidate Feature', 'Model Input?': 'YES', 'Status': 'LOCKED', 'Reason': 'Demographic attribute. Missing akan di-handle sebagai Unknown'},
    {'Column': 'Total_Hadir_2024', 'Final Role': 'Historical Feature', 'Model Input?': 'YES', 'Status': 'LOCKED', 'Reason': 'Informasi historis sebelum periode target'},
    {'Column': 'Total_Hadir_2025', 'Final Role': 'Historical Feature', 'Model Input?': 'YES', 'Status': 'LOCKED', 'Reason': 'Informasi historis/baseline sebelum target outcome'},
    {'Column': 'Total_Hadir_2026', 'Final Role': 'Target-derived/Future information', 'Model Input?': 'NO', 'Status': 'LOCKED OUT', 'Reason': 'Membentuk target (Future outcome data)'},
    {'Column': 'Risiko_Turun', 'Final Role': 'Target / Label', 'Model Input?': 'NO', 'Status': 'LOCKED', 'Reason': 'Outcome variable'}
])

lock_table.to_csv('outputs/audit/phase_3c_feature_lock/feature_lock_table.csv', index=False)

# 3. Leakage Audit
leakage_table = pd.DataFrame([
    {'Leakage Type': 'Target leakage', 'Verdict': 'PASS', 'Evidence': 'Total_Hadir_2026 excludes from features'},
    {'Leakage Type': 'Temporal leakage', 'Verdict': 'PASS', 'Evidence': 'Features only use 2024 and 2025 data, outcome in 2026'},
    {'Leakage Type': 'Identifier leakage', 'Verdict': 'PASS', 'Evidence': 'Nomor is explicitly dropped in ModelTraining'},
    {'Leakage Type': 'Preprocessing leakage', 'Verdict': 'WARNING', 'Evidence': 'pd.get_dummies applied before train_test_split in 04_ModelTraining.ipynb line 387'},
    {'Leakage Type': 'Train-test contamination', 'Verdict': 'WARNING - NOT YET VERIFIED', 'Evidence': 'Need to ensure scaling/imputation strictly fits on train set during modeling phase'},
    {'Leakage Type': 'Derived-feature leakage', 'Verdict': 'PASS', 'Evidence': 'No unapproved derived features found in src/analysis'}
])

leakage_table.to_csv('outputs/audit/phase_3c_feature_lock/leakage_audit.csv', index=False)

print("=== 1. Dataset validation ===")
print(f"Total rows: {total_rows}")
print(f"Total cols: {total_cols}")
print(f"Columns: {cols}")
print(f"Missing values: {missing}")
print(f"Duplicate Nomor: {duplicate_nomor}")
print(f"Unique Nomor: {unique_nomor}")
print(f"Target Distribution: {target_dist}")
