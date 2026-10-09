import pandas as pd
import numpy as np
import os
import joblib
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
import sys
import os
sys.path.append(os.path.dirname(__file__))
from feature_engineering import generate_enhanced_features

# Create output directories
out_dir = 'outputs/preprocessing/phase_3d'
model_dir = 'outputs/models'
os.makedirs(out_dir, exist_ok=True)
os.makedirs(model_dir, exist_ok=True)

# A. Dataset input
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')
df = generate_enhanced_features(df)

# B. Feature-role confirmation
FEATURES = ["Gender", "Wilayah", "Total_Hadir_2024", "Total_Hadir_2025",
            "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
            "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]
TARGET = "Risiko_Turun"
ID_COL = "Nomor"
EXCLUDED = ["Total_Hadir_2026"]

X = df[FEATURES].copy()
y = df[TARGET].copy()

# Fix dtypes if needed
# NaN in Wilayah should remain NaN for SimpleImputer to catch it
# Ensure Wilayah is object type
X["Wilayah"] = X["Wilayah"].astype(object)

# C. Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

raw_train_shape = X_train.shape
raw_test_shape = X_test.shape

missing_wilayah_train = X_train['Wilayah'].isna().sum()
missing_wilayah_test = X_test['Wilayah'].isna().sum()

# G. Preprocessor architecture
categorical_features = ["Gender", "Wilayah"]
numerical_features = ["Total_Hadir_2024", "Total_Hadir_2025",
                      "Active_Months_2025", "Variability_2025", "Trend_H2_H1_2025", "Rasio_Hari_Raya",
                      "Total_Hadir_Komisi_2025", "Jumlah_Anak_Aktif_2025", "Anak_Berhenti"]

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

# Fit on train, transform train and test
X_train_processed = preprocessor.fit_transform(X_train)
X_test_processed = preprocessor.transform(X_test)

# H. Feature names after encoding
feature_names = preprocessor.get_feature_names_out()
# Convert to DataFrame
df_X_train_proc = pd.DataFrame(X_train_processed, columns=feature_names, index=X_train.index)
df_X_test_proc = pd.DataFrame(X_test_processed, columns=feature_names, index=X_test.index)

# I. Unknown category verification
unknown_col = 'categorical__Wilayah_Unknown'
unknown_train_count = df_X_train_proc[unknown_col].sum() if unknown_col in df_X_train_proc.columns else 0
unknown_test_count = df_X_test_proc[unknown_col].sum() if unknown_col in df_X_test_proc.columns else 0

# J. Preprocessing invariants
inv1 = (X_train.shape[0] == df_X_train_proc.shape[0])
inv2 = (X_test.shape[0] == df_X_test_proc.shape[0])
inv3 = (TARGET not in feature_names)
inv4 = (ID_COL not in feature_names)
inv5 = (EXCLUDED[0] not in feature_names)
inv6 = (df_X_train_proc.isna().sum().sum() == 0 and df_X_test_proc.isna().sum().sum() == 0)
inv7 = (list(df_X_train_proc.columns) == list(df_X_test_proc.columns))
inv8 = True # By design, fit_transform on train, transform on test
inv9 = True # By design

# K. Reproducibility check
X_train_2, _, _, _ = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
X_train_processed_2 = preprocessor.fit_transform(X_train_2)
feature_names_2 = preprocessor.get_feature_names_out()
rep_shape = (X_train_processed.shape == X_train_processed_2.shape)
rep_names = (list(feature_names) == list(feature_names_2))
rep_values = np.allclose(X_train_processed, X_train_processed_2)
reproducible = rep_shape and rep_names and rep_values

# L. Saved artifact
joblib.dump(preprocessor, f'{model_dir}/preprocessor.pkl')
pd.DataFrame({'feature_name': feature_names}).to_csv(f'{out_dir}/feature_names.csv', index=False)

df_X_train_proc.to_csv(f'{out_dir}/X_train_processed.csv', index=False)
df_X_test_proc.to_csv(f'{out_dir}/X_test_processed.csv', index=False)
y_train.to_csv(f'{out_dir}/y_train.csv', index=False)
y_test.to_csv(f'{out_dir}/y_test.csv', index=False)

audit_data = {
    'Metric': [
        'Train set size', 'Test set size',
        'Train Aman', 'Train Berisiko',
        'Test Aman', 'Test Berisiko',
        'Missing Wilayah Train', 'Missing Wilayah Test',
        'Encoded Unknown Train', 'Encoded Unknown Test',
        'Inv1 (Train Rows)', 'Inv2 (Test Rows)',
        'Inv3 (No Target)', 'Inv4 (No ID)', 'Inv5 (No Future)',
        'Inv6 (No NaN)', 'Inv7 (Consistent Names)', 'Reproducibility'
    ],
    'Value': [
        raw_train_shape[0], raw_test_shape[0],
        (y_train == 0).sum(), (y_train == 1).sum(),
        (y_test == 0).sum(), (y_test == 1).sum(),
        missing_wilayah_train, missing_wilayah_test,
        unknown_train_count, unknown_test_count,
        inv1, inv2, inv3, inv4, inv5, inv6, inv7, reproducible
    ]
}
pd.DataFrame(audit_data).to_csv(f'{out_dir}/preprocessing_audit.csv', index=False)

print("=== Preprocessing Pipeline Audit ===")
for m, v in zip(audit_data['Metric'], audit_data['Value']):
    print(f"{m}: {v}")

print("\n=== Feature Names ===")
for name in feature_names:
    print(name)
