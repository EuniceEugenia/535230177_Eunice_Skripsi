"""
12_export_dashboard_metrics.py
------------------------------
Exports synchronized model_metrics.json and dataset_metadata.json to both
outputs/dashboard/ and frontend/outputs/dashboard/ using dynamic computations
(zero hardcoded metrics or rationale numbers).
"""

from datetime import datetime
import json
import os
import shutil
import sys

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.analysis.feature_engineering import (  # noqa: E402
    FEATURES,
    TARGET,
    generate_enhanced_features,
    normalize_categorical_columns,
    write_sanitized_public_dashboard_csv,
)
from src.analysis.training_pipeline import (  # noqa: E402
    DEFAULT_PERIOD_METADATA,
    build_dataset_metadata,
    _select_best_model_and_rationale,
)


def main():
    model_dir = "outputs/models"
    out_dir = "outputs/dashboard"
    frontend_out_dir = "frontend/outputs/dashboard"
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(frontend_out_dir, exist_ok=True)

    df = pd.read_csv("dataset/processed/dataset_jemaat_final.csv")
    df = generate_enhanced_features(df)

    X = normalize_categorical_columns(df[FEATURES].copy())
    y = df[TARGET].copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    preprocessor = joblib.load(f"{model_dir}/preprocessor.pkl")
    X_test_processed = preprocessor.transform(X_test)
    feature_names = list(preprocessor.get_feature_names_out())

    rf = joblib.load(f"{model_dir}/rf_final.pkl")
    xgb = joblib.load(f"{model_dir}/xgb_final.pkl")
    with open(f"{model_dir}/final_thresholds.json", "r", encoding="utf-8") as f:
        thresholds = json.load(f)

    # Read best_params & multi-seed stability if available
    rf_params_path = "outputs/modeling/phase_final/rf_best_params.json"
    xgb_params_path = "outputs/modeling/phase_final/xgb_best_params.json"
    rf_params = json.load(open(rf_params_path, encoding="utf-8")) if os.path.isfile(rf_params_path) else {}
    xgb_params = json.load(open(xgb_params_path, encoding="utf-8")) if os.path.isfile(xgb_params_path) else {}

    def compute_model_data(model, threshold, params):
        y_prob = model.predict_proba(X_test_processed)[:, 1]
        y_pred = (y_prob >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test, y_pred, labels=[0, 1]).ravel()
        fpr, tpr, _ = roc_curve(y_test, y_prob)
        return {
            "threshold": float(threshold),
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred, zero_division=0)),
            "recall": float(recall_score(y_test, y_pred, zero_division=0)),
            "f1_score": float(f1_score(y_test, y_pred, zero_division=0)),
            "specificity": float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0,
            "roc_auc": float(roc_auc_score(y_test, y_prob)),
            "pr_auc": float(average_precision_score(y_test, y_prob)),
            "best_params": params,
            "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "roc_curve": {"fpr": fpr.tolist(), "tpr": tpr.tolist()},
        }

    rf_metrics = compute_model_data(rf, thresholds["RF"], rf_params)
    xgb_metrics = compute_model_data(xgb, thresholds["XGB"], xgb_params)

    # Enrich stability with multi-seed robustness CSV if present
    robustness_path = "outputs/modeling/phase_final/multi_seed_robustness.csv"
    if os.path.isfile(robustness_path):
        rob_df = pd.read_csv(robustness_path)
        rf_sub = rob_df[rob_df["Model"] == "Random Forest"]["F1-Score"]
        xgb_sub = rob_df[rob_df["Model"] == "XGBoost"]["F1-Score"]
        rf_metrics["cv_f1_mean"] = round(float(rf_sub.mean()), 4)
        rf_metrics["cv_f1_std"] = round(float(rf_sub.std()), 4)
        xgb_metrics["cv_f1_mean"] = round(float(xgb_sub.mean()), 4)
        xgb_metrics["cv_f1_std"] = round(float(xgb_sub.std()), 4)

    selected_model, rationale = _select_best_model_and_rationale(rf_metrics, xgb_metrics)

    metrics_data = {
        "generated_at": datetime.now().isoformat(),
        "test_set_size": int(len(y_test)),
        "train_set_size": int(len(y_train)),
        "selected_model": selected_model,
        "selection_rationale": rationale,
        "models": {
            "random_forest": rf_metrics,
            "xgboost": xgb_metrics,
        },
    }

    metrics_path = os.path.join(out_dir, "model_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_data, f, indent=4, ensure_ascii=False)

    # Also build synchronized dataset_metadata.json
    dash_path = os.path.join(out_dir, "dashboard_data.csv")
    if os.path.isfile(dash_path):
        df_dash = pd.read_csv(dash_path)
        metadata = build_dataset_metadata(
            df_dash=df_dash,
            metrics_data=metrics_data,
            feature_names=feature_names,
            period_metadata=DEFAULT_PERIOD_METADATA,
            source_filename="dataset_jemaat_final.csv (Baseline Skripsi)",
            label_source="rule_based_gkb",
        )
        with open(os.path.join(out_dir, "dataset_metadata.json"), "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

    print("Syncing outputs/dashboard to frontend/outputs/dashboard (redacting Alamat for public/Vercel)...")
    data_extensions = (".csv", ".json", ".pkl")
    for item in os.listdir(out_dir):
        src = os.path.join(out_dir, item)
        dst = os.path.join(frontend_out_dir, item)
        if os.path.isfile(src) and item.endswith(data_extensions):
            if item == "dashboard_data.csv":
                write_sanitized_public_dashboard_csv(src, dst)
                print(f"Synced & sanitized {item}")
            else:
                shutil.copy2(src, dst)
                print(f"Copied {item}")

    print("\nModel metrics and dataset metadata successfully exported and synced!")


if __name__ == "__main__":
    main()
