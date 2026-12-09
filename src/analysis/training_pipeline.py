"""
Modular & Reproducible Training/Retraining Pipeline for GKB Attendance Risk System.
Supports deterministic 80:20 stratified split, leakage-free ColumnTransformer fitting,
equal 5-Fold CV GridSearchCV for Random Forest and XGBoost, OOF threshold optimization,
empirical best-model selection, TreeSHAP explainability, atomic artifact deployment,
backup snapshots, and 1-click rollback to the thesis baseline.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from datetime import datetime
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402
from sklearn.compose import ColumnTransformer  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import (  # noqa: E402
    GridSearchCV,
    StratifiedKFold,
    cross_val_predict,
    train_test_split,
)
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder  # noqa: E402
from xgboost import XGBClassifier  # noqa: E402

from src.analysis.feature_engineering import (  # noqa: E402
    CATEGORICAL_FEATURES,
    FEATURE_SCHEMA,
    FEATURES,
    ID_COL,
    NON_INPUT_SCHEMA,
    NUMERICAL_FEATURES,
    TARGET,
    clean_feature_label_id,
    normalize_categorical_columns,
    write_sanitized_public_dashboard_csv,
)
from src.analysis.shap_utils import get_rf_explainer, get_xgb_explainer  # noqa: E402


DEFAULT_PERIOD_METADATA = {
    "feature_period_label": "10 Nov – 31 Des 2024 & Jan – Des 2025",
    "target_period_label": "1 Jan – 19 Jul 2026 (29 Minggu)",
    "base_year_label": "2025",
    "prev_year_label": "2024",
    "target_year_label": "2026",
}


def get_project_root(base_dir: str | None = None) -> str:
    """Resolve repository root directory."""
    if base_dir:
        return os.path.abspath(base_dir)
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _copy_if_exists(src: str, dst: str) -> None:
    if os.path.isfile(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def _snapshot_active_artifacts(root: str, target_dir: str, meta: dict[str, Any]) -> None:
    """Copy current active models, dashboard artifacts, sheets, and beeswarm figures."""
    os.makedirs(target_dir, exist_ok=True)
    dirs_to_copy = [
        ("outputs/models", "models"),
        ("outputs/dashboard", "dashboard"),
        ("outputs/sheets", "sheets"),
    ]
    for rel_src, rel_dst in dirs_to_copy:
        src_dir = os.path.join(root, rel_src)
        dst_dir = os.path.join(target_dir, rel_dst)
        if os.path.isdir(src_dir):
            os.makedirs(dst_dir, exist_ok=True)
            for fname in os.listdir(src_dir):
                full_src = os.path.join(src_dir, fname)
                if os.path.isfile(full_src):
                    shutil.copy2(full_src, os.path.join(dst_dir, fname))

    # Ensure dashboard_data.csv is captured even on a fresh public clone where local outputs/dashboard/dashboard_data.csv is gitignored
    dash_backup_csv = os.path.join(target_dir, "dashboard", "dashboard_data.csv")
    if not os.path.isfile(dash_backup_csv):
        _copy_if_exists(
            os.path.join(root, "frontend", "outputs", "dashboard", "dashboard_data.csv"),
            dash_backup_csv,
        )

    fig_dst = os.path.join(target_dir, "figures")
    os.makedirs(fig_dst, exist_ok=True)
    for fig_name in ("shap_rf_beeswarm.png", "shap_xgb_beeswarm.png"):
        _copy_if_exists(
            os.path.join(root, "frontend", "public", "figures", fig_name),
            os.path.join(fig_dst, fig_name),
        )

    with open(os.path.join(target_dir, "backup_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


def ensure_baseline_backup(base_dir: str | None = None) -> str:
    """
    Create permanent snapshot of the original thesis baseline artifacts if it does not
    exist yet so rollback to the 935-member baseline is always available.
    """
    root = get_project_root(base_dir)
    baseline_dir = os.path.join(root, "outputs", "backups", "baseline_skripsi")
    if os.path.isdir(baseline_dir) and os.path.isfile(
        os.path.join(baseline_dir, "dashboard", "dashboard_data.csv")
    ):
        return baseline_dir

    metrics_path = os.path.join(root, "outputs", "dashboard", "model_metrics.json")
    metrics = {}
    if os.path.isfile(metrics_path):
        with open(metrics_path, "r", encoding="utf-8") as f:
            metrics = json.load(f)

    dash_path = os.path.join(root, "outputs", "dashboard", "dashboard_data.csv")
    if not os.path.isfile(dash_path):
        dash_path = os.path.join(root, "frontend", "outputs", "dashboard", "dashboard_data.csv")
    pop = int(len(pd.read_csv(dash_path))) if os.path.isfile(dash_path) else 935

    meta = {
        "backup_id": "baseline_skripsi",
        "label": "Model Baseline Skripsi Asli (935 Jemaat)",
        "created_at": datetime.now().isoformat(),
        "population": pop,
        "selected_model": metrics.get("selected_model", "random_forest"),
        "is_baseline": True,
    }
    _snapshot_active_artifacts(root, baseline_dir, meta)
    return baseline_dir


def list_backups(base_dir: str | None = None) -> list[dict[str, Any]]:
    """Return available backup snapshots sorted with baseline_skripsi first."""
    root = get_project_root(base_dir)
    backups_root = os.path.join(root, "outputs", "backups")
    if not os.path.isdir(backups_root):
        return []

    items = []
    for name in sorted(os.listdir(backups_root), reverse=True):
        bdir = os.path.join(backups_root, name)
        if not os.path.isdir(bdir):
            continue
        meta_path = os.path.join(bdir, "backup_meta.json")
        if os.path.isfile(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
        else:
            meta = {"backup_id": name, "label": name, "is_baseline": name == "baseline_skripsi"}
        items.append(meta)

    items.sort(key=lambda x: (0 if x.get("backup_id") == "baseline_skripsi" else 1, x.get("created_at", "")))
    return items


def restore_backup_snapshot(
    base_dir: str | None = None,
    backup_id: str = "baseline_skripsi",
) -> dict[str, Any]:
    """Restore model, dashboard, sheets, and beeswarm figure artifacts from a backup snapshot."""
    root = get_project_root(base_dir)
    bdir = os.path.join(root, "outputs", "backups", backup_id)
    if not os.path.isdir(bdir):
        raise FileNotFoundError(f"Backup '{backup_id}' tidak ditemukan.")

    # Restore models
    src_models = os.path.join(bdir, "models")
    dst_models = os.path.join(root, "outputs", "models")
    if os.path.isdir(src_models):
        os.makedirs(dst_models, exist_ok=True)
        for fname in os.listdir(src_models):
            _copy_if_exists(os.path.join(src_models, fname), os.path.join(dst_models, fname))

    # Restore dashboard to both outputs/dashboard and frontend/outputs/dashboard
    src_dash = os.path.join(bdir, "dashboard")
    dst_dash = os.path.join(root, "outputs", "dashboard")
    dst_fe_dash = os.path.join(root, "frontend", "outputs", "dashboard")
    if os.path.isdir(src_dash):
        os.makedirs(dst_dash, exist_ok=True)
        os.makedirs(dst_fe_dash, exist_ok=True)
        for fname in os.listdir(src_dash):
            if fname == "model_history.json":
                continue  # Preserve audit trail of history entries across rollbacks
            src_f = os.path.join(src_dash, fname)
            _copy_if_exists(src_f, os.path.join(dst_dash, fname))
            if fname == "dashboard_data.csv" and os.path.isfile(src_f):
                write_sanitized_public_dashboard_csv(src_f, os.path.join(dst_fe_dash, fname))
            elif fname.endswith((".csv", ".json", ".pkl")):
                _copy_if_exists(src_f, os.path.join(dst_fe_dash, fname))

    # Restore sheets to all 3 synced locations
    src_sheets = os.path.join(bdir, "sheets")
    if os.path.isdir(src_sheets):
        for rel in ("outputs/sheets", "frontend/public/sheets", "frontend/outputs/sheets"):
            dst_s = os.path.join(root, rel)
            os.makedirs(dst_s, exist_ok=True)
            for fname in os.listdir(src_sheets):
                _copy_if_exists(os.path.join(src_sheets, fname), os.path.join(dst_s, fname))

    # Restore beeswarm figures
    src_figs = os.path.join(bdir, "figures")
    if os.path.isdir(src_figs):
        for rel in ("figures", "frontend/public/figures"):
            dst_f = os.path.join(root, rel)
            os.makedirs(dst_f, exist_ok=True)
            for fname in os.listdir(src_figs):
                _copy_if_exists(os.path.join(src_figs, fname), os.path.join(dst_f, fname))

    # Record rollback event in history
    history_path = os.path.join(dst_dash, "model_history.json")
    history = _load_json_safe(history_path, default=[])
    metrics = _load_json_safe(os.path.join(dst_dash, "model_metrics.json"), default={})
    df_restored = pd.read_csv(os.path.join(dst_dash, "dashboard_data.csv"))

    # If baseline backup predated dataset_metadata.json, synthesize clean metadata
    meta_path = os.path.join(dst_dash, "dataset_metadata.json")
    if not os.path.isfile(meta_path):
        restored_meta = build_dataset_metadata(
            df_dash=df_restored,
            metrics_data=metrics,
            feature_names=list(joblib.load(os.path.join(dst_dash, "feature_names.pkl"))),
            period_metadata=DEFAULT_PERIOD_METADATA,
            source_filename="dataset_jemaat_final.csv (Baseline Skripsi)",
            label_source="rule_based_gkb",
        )
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(restored_meta, f, indent=2, ensure_ascii=False)
        _copy_if_exists(meta_path, os.path.join(dst_fe_dash, "dataset_metadata.json"))

    history.insert(
        0,
        {
            "event": "rollback",
            "timestamp": datetime.now().isoformat(),
            "backup_id": backup_id,
            "population": int(len(df_restored)),
            "selected_model": metrics.get("selected_model", "random_forest"),
            "rf_f1": round(metrics.get("models", {}).get("random_forest", {}).get("f1_score", 0.0), 4),
            "xgb_f1": round(metrics.get("models", {}).get("xgboost", {}).get("f1_score", 0.0), 4),
        },
    )
    history = history[:25]
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)
    _copy_if_exists(history_path, os.path.join(dst_fe_dash, "model_history.json"))

    return {
        "restored_backup_id": backup_id,
        "population": int(len(df_restored)),
        "selected_model": metrics.get("selected_model", "random_forest"),
        "metrics": metrics.get("models", {}),
    }


def _load_json_safe(path: str, default: Any) -> Any:
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def _optimize_threshold_oof(
    y_true: pd.Series | np.ndarray,
    y_prob: np.ndarray,
) -> tuple[float, list[dict[str, Any]]]:
    """Optimize decision threshold over [0.20, 0.80] step 0.05 maximizing F1-Score."""
    thresholds = np.arange(0.20, 0.85, 0.05)
    best_f1 = -1.0
    best_t = 0.50
    rows = []
    for t in thresholds:
        t_val = round(float(t), 2)
        y_pred = (y_prob >= t_val).astype(int)
        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        tn, fp, fn, tp = cm.ravel()
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        f1 = float(f1_score(y_true, y_pred, zero_division=0))
        spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
        rows.append(
            {
                "threshold": t_val,
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "specificity": round(spec, 4),
                "fp": int(fp),
                "fn": int(fn),
            }
        )
        if f1 > best_f1:
            best_f1 = f1
            best_t = t_val
    return best_t, rows


def _evaluate_model_metrics(
    model: Any,
    X_test_proc: np.ndarray,
    y_test: pd.Series | np.ndarray,
    threshold: float,
    best_params: dict[str, Any],
    cv_f1_mean: float,
    cv_f1_std: float,
) -> dict[str, Any]:
    """Compute complete evaluation dictionary for one candidate model."""
    y_prob = model.predict_proba(X_test_proc)[:, 1]
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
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
        "cv_f1_mean": round(float(cv_f1_mean), 4),
        "cv_f1_std": round(float(cv_f1_std), 4),
        "best_params": best_params,
        "cm": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "roc_curve": {"fpr": fpr.tolist(), "tpr": tpr.tolist()},
    }


def _select_best_model_and_rationale(
    rf_metrics: dict[str, Any],
    xgb_metrics: dict[str, Any],
) -> tuple[str, dict[str, str]]:
    """
    Empirically select the winning candidate model (RF vs XGB) without bias,
    based on F1-Score (primary), ROC-AUC (tie-breaker), and Recall (second tie-breaker).
    """
    rf_key = (
        round(rf_metrics["f1_score"], 6),
        round(rf_metrics["roc_auc"], 6),
        round(rf_metrics["recall"], 6),
    )
    xgb_key = (
        round(xgb_metrics["f1_score"], 6),
        round(xgb_metrics["roc_auc"], 6),
        round(xgb_metrics["recall"], 6),
    )

    selected = "random_forest" if rf_key >= xgb_key else "xgboost"
    winner_name = "Random Forest" if selected == "random_forest" else "XGBoost"
    runner_name = "XGBoost" if selected == "random_forest" else "Random Forest"
    w = rf_metrics if selected == "random_forest" else xgb_metrics
    r = xgb_metrics if selected == "random_forest" else rf_metrics

    core_metrics = [
        ("Accuracy", "accuracy"),
        ("Precision", "precision"),
        ("Recall", "recall"),
        ("F1-Score", "f1_score"),
        ("Specificity", "specificity"),
        ("ROC-AUC", "roc_auc"),
    ]
    won_names = [label for label, key in core_metrics if w[key] > r[key] + 1e-9]
    total_risk_test = w["cm"]["tp"] + w["cm"]["fn"]

    rationale = {
        "primary_metric": f"F1-Score ({w['f1_score']:.4f} vs {r['f1_score']:.4f})",
        "metrics_won": (
            f"{len(won_names)} dari {len(core_metrics)} metrik utama test set diungguli {winner_name}"
            + (f" ({', '.join(won_names)})" if won_names else "")
        ),
        "stability": (
            f"Validasi 5-Fold Stratified CV F1-Score: Random Forest "
            f"{rf_metrics.get('cv_f1_mean', 0):.4f} ± {rf_metrics.get('cv_f1_std', 0):.4f} "
            f"vs XGBoost {xgb_metrics.get('cv_f1_mean', 0):.4f} ± {xgb_metrics.get('cv_f1_std', 0):.4f}"
        ),
        "recall_comparison": (
            f"Random Forest mendeteksi {rf_metrics['cm']['tp']} dari {total_risk_test} jemaat berisiko "
            f"(Recall {rf_metrics['recall'] * 100:.2f}%), sedangkan XGBoost mendeteksi "
            f"{xgb_metrics['cm']['tp']} dari {total_risk_test} (Recall {xgb_metrics['recall'] * 100:.2f}%)."
        ),
        "conclusion_id": (
            f"{winner_name} ditetapkan secara empiris sebagai model terpilih untuk operasional dasbor "
            f"dibanding {runner_name} berdasarkan F1-Score kelas Berisiko tertinggi ({w['f1_score'] * 100:.2f}%) "
            f"dan keseimbangan Precision–Recall pada test set."
        ),
    }
    return selected, rationale


def build_dataset_metadata(
    df_dash: pd.DataFrame,
    metrics_data: dict[str, Any],
    feature_names: list[str],
    period_metadata: dict[str, str] | None = None,
    source_filename: str = "dataset_jemaat_final.csv",
    label_source: str = "rule_based_gkb",
) -> dict[str, Any]:
    """Construct dynamic single-source-of-truth metadata JSON for API & UI."""
    periods = {**DEFAULT_PERIOD_METADATA, **(period_metadata or {})}
    n_total = int(len(df_dash))
    n_test = int(metrics_data.get("test_set_size", round(n_total * 0.2)))
    n_train = max(n_total - n_test, 0)

    n_actual_risk = int((df_dash[TARGET] == 1).sum()) if TARGET in df_dash.columns else 0
    n_actual_aman = n_total - n_actual_risk
    inactive_mask = df_dash["Total_Hadir_2025"] == 0
    n_inactive = int(inactive_mask.sum())

    selected_model = metrics_data.get("selected_model", "random_forest")
    model_info = metrics_data.get("models", {}).get(selected_model, {})
    prob_col = "RF_Prob" if selected_model == "random_forest" else "XGB_Prob"
    thresh = float(model_info.get("threshold", 0.45))

    active_df = df_dash[~inactive_mask]
    n_pred_risk = int((active_df[prob_col] >= thresh).sum()) if prob_col in active_df.columns else 0
    n_pred_aman = int(len(active_df) - n_pred_risk)

    wilayah_display = (
        df_dash["Wilayah"]
        .fillna("Unknown")
        .astype(str)
        .replace({"LK": "Luar Kota", "Luar Kota (Jakarta)": "Luar Kota"})
        .unique()
        .tolist()
    )

    def _wilayah_sort_key(w: str) -> tuple[int, int, str]:
        if w.isdigit():
            return (0, int(w), w)
        if w == "Luar Kota":
            return (1, 0, w)
        return (2, 0, w)

    wilayah_sorted = sorted(wilayah_display, key=_wilayah_sort_key)

    return {
        "generated_at": metrics_data.get("generated_at", datetime.now().isoformat()),
        "source_filename": source_filename,
        "label_source": label_source,
        "selected_model": selected_model,
        "selected_model_label": "Random Forest" if selected_model == "random_forest" else "XGBoost",
        "periods": periods,
        "dataset_summary": {
            "total_members": n_total,
            "train_size": n_train,
            "test_size": n_test,
            "actual_aman": n_actual_aman,
            "actual_berisiko": n_actual_risk,
            "imbalance_ratio_aman_pct": round((n_actual_aman / n_total) * 100, 2) if n_total else 0.0,
            "imbalance_ratio_risk_pct": round((n_actual_risk / n_total) * 100, 2) if n_total else 0.0,
            "inactive_2025_count": n_inactive,
            "active_2025_count": n_total - n_inactive,
            "predicted_berisiko": n_pred_risk,
            "predicted_aman": n_pred_aman,
            "predicted_tidak_aktif": n_inactive,
            "input_feature_count": len(FEATURES),
            "categorical_feature_count": len(CATEGORICAL_FEATURES),
            "numerical_feature_count": len(NUMERICAL_FEATURES),
            "encoded_feature_count": len(feature_names),
            "wilayah_count": len(wilayah_sorted),
            "wilayah_categories": wilayah_sorted,
            "has_monthly_timeline": any(str(c).startswith("M_") for c in df_dash.columns),
        },
        "feature_schema": FEATURE_SCHEMA,
        "non_input_schema": NON_INPUT_SCHEMA,
    }


def _export_visit_template_for_dir(
    df_dash: pd.DataFrame,
    selected_model: str,
    threshold: float,
    out_dir: str,
) -> pd.DataFrame:
    """Generate synchronized Template_Kunjungan_TPW.xlsx and kunjungan_tpw.csv."""
    os.makedirs(out_dir, exist_ok=True)
    df = df_dash.copy()
    prob_col = "RF_Prob" if selected_model == "random_forest" else "XGB_Prob"

    df["Active_Risk_Label"] = df[prob_col].apply(
        lambda x: "Berisiko" if x >= threshold else "Aman"
    )
    df.loc[df["Total_Hadir_2025"] == 0, "Active_Risk_Label"] = "Tidak Aktif"

    df_sorted = df.sort_values(by=[prob_col, "Nomor"], ascending=[False, True])
    active = df_sorted[df_sorted["Active_Risk_Label"] != "Tidak Aktif"]
    inactive = df_sorted[df_sorted["Active_Risk_Label"] == "Tidak Aktif"].copy()
    inactive["_num"] = pd.to_numeric(inactive["Nomor"], errors="coerce").fillna(999999)
    inactive = inactive.sort_values(by="_num", ascending=True).drop(columns=["_num"])
    ordered = pd.concat([active, inactive]).reset_index(drop=True)

    template_df = pd.DataFrame()
    template_df["Peringkat"] = range(1, len(ordered) + 1)
    template_df["Nomor"] = ordered["Nomor"].astype(str)
    template_df["Wilayah"] = (
        ordered["Wilayah"]
        .fillna("Unknown")
        .astype(str)
        .replace({"LK": "Luar Kota", "Luar Kota (Jakarta)": "Luar Kota"})
    )
    template_df["Status_Prioritas"] = ordered["Active_Risk_Label"]
    template_df["Probabilitas_Risiko"] = (ordered[prob_col] * 100).round(2).astype(str) + "%"
    template_df.loc[ordered["Active_Risk_Label"] == "Tidak Aktif", "Probabilitas_Risiko"] = "N/A"
    template_df["Status_Kunjungan"] = "Belum Dikunjungi"
    template_df["Tanggal_Kunjungan"] = ""
    template_df["Petugas_TPW"] = ""
    template_df["Catatan_Pastoral"] = ""

    wb = Workbook()
    ws = wb.active
    ws.title = "Kunjungan_TPW"
    ws.views.sheetView[0].showGridLines = True

    headers = list(template_df.columns)
    ws.append(headers)
    ws.row_dimensions[1].height = 28

    header_fill = PatternFill(start_color="6B21A8", end_color="6B21A8", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Border(
        left=Side(style="thin", color="E5E7EB"),
        right=Side(style="thin", color="E5E7EB"),
        top=Side(style="thin", color="E5E7EB"),
        bottom=Side(style="thin", color="E5E7EB"),
    )

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_align

    for row_data in template_df.itertuples(index=False):
        ws.append(list(row_data))

    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    reg_font = Font(name="Calibri", size=10)
    bold_font = Font(name="Calibri", size=10, bold=True)
    risk_fills = {
        "Berisiko": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
        "Aman": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
        "Tidak Aktif": PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid"),
    }
    risk_fonts = {
        "Berisiko": Font(name="Calibri", size=10, bold=True, color="991B1B"),
        "Aman": Font(name="Calibri", size=10, bold=True, color="166534"),
        "Tidak Aktif": Font(name="Calibri", size=10, bold=True, color="4B5563"),
    }

    row_count = len(template_df)
    for row_idx in range(2, row_count + 2):
        ws.row_dimensions[row_idx].height = 20
        for col_idx in range(1, 10):
            c = ws.cell(row=row_idx, column=col_idx)
            c.border = thin
            c.font = bold_font if col_idx == 2 else reg_font
            c.alignment = align_left if col_idx in (8, 9) else align_center
            if col_idx == 4:
                st = str(c.value)
                c.font = risk_fonts.get(st, reg_font)
                if st in risk_fills:
                    c.fill = risk_fills[st]
            elif col_idx == 7:
                c.number_format = "YYYY-MM-DD"

    dv = DataValidation(
        type="list",
        formula1='"Belum Dikunjungi,Sudah Dikunjungi"',
        allow_blank=False,
        showDropDown=True,
    )
    ws.add_data_validation(dv)
    dv.add(f"F2:F{row_count + 1}")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{row_count + 1}"

    widths = {"A": 12, "B": 14, "C": 14, "D": 18, "E": 20, "F": 22, "G": 20, "H": 26, "I": 36}
    for letter, w in widths.items():
        ws.column_dimensions[letter].width = w

    wb.save(os.path.join(out_dir, "Template_Kunjungan_TPW.xlsx"))
    template_df.to_csv(os.path.join(out_dir, "kunjungan_tpw.csv"), index=False)
    return template_df


def _render_beeswarm_png(
    shap_matrix: np.ndarray,
    X_proc: np.ndarray,
    clean_names: list[str],
    title: str,
    out_path: str,
) -> None:
    """Render 300 DPI SHAP Beeswarm PNG safely in headless mode."""
    plt.figure(figsize=(10, 6), dpi=300)
    shap.summary_plot(shap_matrix, X_proc, feature_names=clean_names, show=False)
    plt.title(title, fontsize=13, weight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()


def run_full_retraining_pipeline(
    df_dataset: pd.DataFrame,
    base_dir: str | None = None,
    period_metadata: dict[str, str] | None = None,
    label_source: str = "verified_column",
    source_filename: str = "uploaded_dataset.csv",
    generate_beeswarm: bool = True,
) -> dict[str, Any]:
    """
    Execute the complete deterministic retraining workflow:
    1. Backup previous active artifacts (+ ensure permanent baseline_skripsi backup)
    2. Stratified 80:20 train-test split (random_state=42)
    3. Fit ColumnTransformer strictly on X_train (zero preprocessing leakage)
    4. Equal 5-Fold Stratified CV GridSearchCV for Random Forest and XGBoost
    5. Out-of-Fold threshold optimization maximizing F1-Score
    6. Empirical test evaluation & automatic best-model selection
    7. TreeSHAP computation for both models + 300 DPI Beeswarm regeneration
    8. Atomic swap to outputs/ & frontend/outputs/ + history recording
    """
    t0 = time.perf_counter()
    root = get_project_root(base_dir)
    ensure_baseline_backup(root)

    # Capture "before" metrics snapshot for comparison report
    prev_metrics_path = os.path.join(root, "outputs", "dashboard", "model_metrics.json")
    prev_dash_path = os.path.join(root, "outputs", "dashboard", "dashboard_data.csv")
    if not os.path.isfile(prev_dash_path):
        prev_dash_path = os.path.join(root, "frontend", "outputs", "dashboard", "dashboard_data.csv")
    before_metrics = _load_json_safe(prev_metrics_path, default={})
    before_pop = int(len(pd.read_csv(prev_dash_path))) if os.path.isfile(prev_dash_path) else 0

    # Prepare clean feature matrix X (strictly 11 locked features) & target y
    df = df_dataset.copy().reset_index(drop=True)
    df = normalize_categorical_columns(df, keep_na_for_imputer=False)
    X = df[FEATURES].copy()
    y = df[TARGET].astype(int).copy()

    # Ensure zero leakage
    assert TARGET not in X.columns and ID_COL not in X.columns and "Total_Hadir_2026" not in X.columns

    # Stratified 80:20 split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    # Preprocessor fit strictly on X_train
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
            ("numerical", "passthrough", NUMERICAL_FEATURES),
        ]
    )

    X_train_proc = preprocessor.fit_transform(X_train)
    X_test_proc = preprocessor.transform(X_test)
    X_all_proc = preprocessor.transform(X)
    feature_names = preprocessor.get_feature_names_out()

    # Dynamic class weighting
    n_neg = int((y_train == 0).sum())
    n_pos = int((y_train == 1).sum())
    scale_pos_weight_val = float(n_neg / max(n_pos, 1))

    cv_splits = min(5, n_neg, n_pos)
    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=42)

    # Equal hyperparameter tuning for RF and XGB
    rf_param_grid = {
        "n_estimators": [100, 200],
        "max_depth": [None, 5, 10],
        "min_samples_leaf": [1, 5],
    }
    rf_grid = GridSearchCV(
        RandomForestClassifier(class_weight="balanced", random_state=42, n_jobs=1),
        rf_param_grid,
        cv=cv,
        scoring="f1",
        n_jobs=1,
    )
    rf_grid.fit(X_train_proc, y_train)
    best_rf = rf_grid.best_estimator_
    rf_cv_mean = float(rf_grid.cv_results_["mean_test_score"][rf_grid.best_index_])
    rf_cv_std = float(rf_grid.cv_results_["std_test_score"][rf_grid.best_index_])

    xgb_param_grid = {
        "n_estimators": [100, 200],
        "max_depth": [3, 5],
        "learning_rate": [0.01, 0.1],
    }
    xgb_grid = GridSearchCV(
        XGBClassifier(
            scale_pos_weight=scale_pos_weight_val,
            random_state=42,
            eval_metric="logloss",
            n_jobs=1,
        ),
        xgb_param_grid,
        cv=cv,
        scoring="f1",
        n_jobs=1,
    )
    xgb_grid.fit(X_train_proc, y_train)
    best_xgb = xgb_grid.best_estimator_
    xgb_cv_mean = float(xgb_grid.cv_results_["mean_test_score"][xgb_grid.best_index_])
    xgb_cv_std = float(xgb_grid.cv_results_["std_test_score"][xgb_grid.best_index_])

    # Out-of-Fold threshold optimization on training set only
    oof_rf = cross_val_predict(best_rf, X_train_proc, y_train, cv=cv, method="predict_proba")[:, 1]
    oof_xgb = cross_val_predict(best_xgb, X_train_proc, y_train, cv=cv, method="predict_proba")[:, 1]
    best_t_rf, _ = _optimize_threshold_oof(y_train, oof_rf)
    best_t_xgb, _ = _optimize_threshold_oof(y_train, oof_xgb)

    # Evaluate on held-out test set
    rf_eval = _evaluate_model_metrics(
        best_rf, X_test_proc, y_test, best_t_rf, rf_grid.best_params_, rf_cv_mean, rf_cv_std
    )
    xgb_eval = _evaluate_model_metrics(
        best_xgb, X_test_proc, y_test, best_t_xgb, xgb_grid.best_params_, xgb_cv_mean, xgb_cv_std
    )
    selected_model, rationale = _select_best_model_and_rationale(rf_eval, xgb_eval)

    generated_at = datetime.now().isoformat()
    metrics_data = {
        "generated_at": generated_at,
        "test_set_size": int(len(y_test)),
        "train_set_size": int(len(y_train)),
        "selected_model": selected_model,
        "selection_rationale": rationale,
        "models": {
            "random_forest": rf_eval,
            "xgboost": xgb_eval,
        },
    }

    # Full-population predictions
    rf_prob_all = best_rf.predict_proba(X_all_proc)[:, 1]
    rf_pred_all = (rf_prob_all >= best_t_rf).astype(int)
    xgb_prob_all = best_xgb.predict_proba(X_all_proc)[:, 1]
    xgb_pred_all = (xgb_prob_all >= best_t_xgb).astype(int)

    # Build dashboard dataframe
    base_cols = [
        ID_COL,
        "Gender",
        "Alamat",
        "Wilayah",
        "Total_Hadir_2024",
        "Total_Hadir_2025",
        "Active_Months_2025",
        "Variability_2025",
        "Trend_H2_H1_2025",
        "Rasio_Hari_Raya",
        "Detail_Hari_Raya",
        "Total_Hadir_Komisi_2025",
        "Jumlah_Anak_Aktif_2025",
        "Anak_Berhenti",
        TARGET,
    ]
    df_dash = pd.DataFrame()
    for col in base_cols:
        if col in df.columns:
            df_dash[col] = df[col]
        elif col == "Alamat":
            df_dash[col] = "Tidak Diketahui"
        elif col == "Detail_Hari_Raya":
            df_dash[col] = ""
    df_dash["RF_Prob"] = rf_prob_all
    df_dash["RF_Pred"] = rf_pred_all
    df_dash["XGB_Prob"] = xgb_prob_all
    df_dash["XGB_Pred"] = xgb_pred_all

    # Preserve monthly attendance columns if available in input dataframe
    for col in df.columns:
        if str(col).startswith("M_"):
            df_dash[col] = df[col].values

    # TreeSHAP computation for both candidate models
    explainer_rf = get_rf_explainer(best_rf)
    explainer_xgb = get_xgb_explainer(best_xgb)
    shap_values_rf = explainer_rf.shap_values(X_all_proc)
    if isinstance(shap_values_rf, list):
        shap_values_rf = shap_values_rf[1]
    shap_values_xgb = explainer_xgb.shap_values(X_all_proc)

    feature_labels = {feat: clean_feature_label_id(feat) for feat in feature_names}
    clean_names = [feature_labels[f] for f in feature_names]

    dataset_metadata = build_dataset_metadata(
        df_dash=df_dash,
        metrics_data=metrics_data,
        feature_names=list(feature_names),
        period_metadata=period_metadata,
        source_filename=source_filename,
        label_source=label_source,
    )

    # Stage everything in a temporary directory before touching active outputs
    with tempfile.TemporaryDirectory() as tmp_dir:
        st_models = os.path.join(tmp_dir, "models")
        st_dash = os.path.join(tmp_dir, "dashboard")
        st_sheets = os.path.join(tmp_dir, "sheets")
        st_figs = os.path.join(tmp_dir, "figures")
        for d in (st_models, st_dash, st_sheets, st_figs):
            os.makedirs(d, exist_ok=True)

        joblib.dump(preprocessor, os.path.join(st_models, "preprocessor.pkl"))
        joblib.dump(best_rf, os.path.join(st_models, "rf_final.pkl"))
        joblib.dump(best_xgb, os.path.join(st_models, "xgb_final.pkl"))
        with open(os.path.join(st_models, "final_thresholds.json"), "w", encoding="utf-8") as f:
            json.dump({"RF": best_t_rf, "XGB": best_t_xgb}, f, indent=2)

        df_dash.to_csv(os.path.join(st_dash, "dashboard_data.csv"), index=False)
        with open(os.path.join(st_dash, "feature_labels.json"), "w", encoding="utf-8") as f:
            json.dump(feature_labels, f, indent=2, ensure_ascii=False)
        with open(os.path.join(st_dash, "model_metrics.json"), "w", encoding="utf-8") as f:
            json.dump(metrics_data, f, indent=4, ensure_ascii=False)
        with open(os.path.join(st_dash, "dataset_metadata.json"), "w", encoding="utf-8") as f:
            json.dump(dataset_metadata, f, indent=2, ensure_ascii=False)

        joblib.dump(explainer_rf, os.path.join(st_dash, "explainer_rf.pkl"))
        joblib.dump(explainer_xgb, os.path.join(st_dash, "explainer_xgb.pkl"))
        joblib.dump(shap_values_rf, os.path.join(st_dash, "shap_values_rf.pkl"))
        joblib.dump(shap_values_xgb, os.path.join(st_dash, "shap_values_xgb.pkl"))
        joblib.dump(X_all_proc, os.path.join(st_dash, "X_processed.pkl"))
        joblib.dump(feature_names, os.path.join(st_dash, "feature_names.pkl"))

        sel_thresh = best_t_rf if selected_model == "random_forest" else best_t_xgb
        _export_visit_template_for_dir(df_dash, selected_model, sel_thresh, st_sheets)

        if generate_beeswarm:
            rf_bee = shap_values_rf[:, :, 1] if len(shap_values_rf.shape) == 3 else shap_values_rf
            _render_beeswarm_png(
                rf_bee,
                X_all_proc,
                clean_names,
                "Distribusi Efek Fitur SHAP (Beeswarm) - Random Forest",
                os.path.join(st_figs, "shap_rf_beeswarm.png"),
            )
            _render_beeswarm_png(
                shap_values_xgb,
                X_all_proc,
                clean_names,
                "Distribusi Efek Fitur SHAP (Beeswarm) - XGBoost",
                os.path.join(st_figs, "shap_xgb_beeswarm.png"),
            )

        # Backup current active artifacts before atomic copy
        ts_id = datetime.now().strftime("backup_%Y%m%d_%H%M%S")
        backup_dir = os.path.join(root, "outputs", "backups", ts_id)
        _snapshot_active_artifacts(
            root,
            backup_dir,
            {
                "backup_id": ts_id,
                "label": f"Snapshot Sebelum Update ({datetime.now().strftime('%d %b %Y %H:%M')})",
                "created_at": generated_at,
                "population": before_pop,
                "selected_model": before_metrics.get("selected_model", "random_forest"),
                "is_baseline": False,
            },
        )

        # Atomic copy from staging to active destinations
        dst_models = os.path.join(root, "outputs", "models")
        dst_dash = os.path.join(root, "outputs", "dashboard")
        dst_fe_dash = os.path.join(root, "frontend", "outputs", "dashboard")
        os.makedirs(dst_models, exist_ok=True)
        os.makedirs(dst_dash, exist_ok=True)
        os.makedirs(dst_fe_dash, exist_ok=True)

        for fname in os.listdir(st_models):
            shutil.copy2(os.path.join(st_models, fname), os.path.join(dst_models, fname))

        for fname in os.listdir(st_dash):
            src_f = os.path.join(st_dash, fname)
            shutil.copy2(src_f, os.path.join(dst_dash, fname))
            if fname == "dashboard_data.csv":
                write_sanitized_public_dashboard_csv(src_f, os.path.join(dst_fe_dash, fname))
            elif fname.endswith((".csv", ".json", ".pkl")):
                shutil.copy2(src_f, os.path.join(dst_fe_dash, fname))

        for rel in ("outputs/sheets", "frontend/public/sheets", "frontend/outputs/sheets"):
            dst_s = os.path.join(root, rel)
            os.makedirs(dst_s, exist_ok=True)
            for fname in os.listdir(st_sheets):
                shutil.copy2(os.path.join(st_sheets, fname), os.path.join(dst_s, fname))

        if generate_beeswarm:
            for rel in ("figures", "frontend/public/figures"):
                dst_f = os.path.join(root, rel)
                os.makedirs(dst_f, exist_ok=True)
                for fname in os.listdir(st_figs):
                    shutil.copy2(os.path.join(st_figs, fname), os.path.join(dst_f, fname))

    duration_sec = round(time.perf_counter() - t0, 2)

    # Append to model_history.json
    history_path = os.path.join(root, "outputs", "dashboard", "model_history.json")
    history = _load_json_safe(history_path, default=[])
    history_entry = {
        "event": "retrain",
        "timestamp": generated_at,
        "source_filename": source_filename,
        "label_source": label_source,
        "backup_id": ts_id,
        "population": int(len(df_dash)),
        "test_set_size": int(len(y_test)),
        "selected_model": selected_model,
        "rf_f1": round(rf_eval["f1_score"], 4),
        "rf_recall": round(rf_eval["recall"], 4),
        "rf_threshold": best_t_rf,
        "xgb_f1": round(xgb_eval["f1_score"], 4),
        "xgb_recall": round(xgb_eval["recall"], 4),
        "xgb_threshold": best_t_xgb,
        "duration_seconds": duration_sec,
        "periods": dataset_metadata["periods"],
    }
    history.insert(0, history_entry)
    history = history[:25]
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)
    _copy_if_exists(
        history_path,
        os.path.join(root, "frontend", "outputs", "dashboard", "model_history.json"),
    )

    return {
        "status": "success",
        "duration_seconds": duration_sec,
        "backup_id": ts_id,
        "selected_model": selected_model,
        "selection_rationale": rationale,
        "before": {
            "population": before_pop,
            "selected_model": before_metrics.get("selected_model", "random_forest"),
            "models": before_metrics.get("models", {}),
        },
        "after": {
            "population": int(len(df_dash)),
            "selected_model": selected_model,
            "models": metrics_data["models"],
            "dataset_summary": dataset_metadata["dataset_summary"],
            "periods": dataset_metadata["periods"],
        },
        "history_entry": history_entry,
    }
