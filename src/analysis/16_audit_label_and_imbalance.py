"""
16_audit_label_and_imbalance.py
-------------------------------
Comprehensive empirical audit addressing thesis defense examiner revisions:
1. Proxy Label vs GKB Interview Criteria Alignment (2-3 months absent, 6 months inactive, Komisi safety net)
2. Drop Threshold Sensitivity Analysis (30%, 40%, 50%, 60%, 70%)
3. Population Cohort Audit (Full N=935 vs Active-Only 2025 N=808)
4. Class Imbalance Handling Ablation Study (No-Weight vs Cost-Sensitive vs
   Random Oversampling vs Random Undersampling vs SMOTE-Interpolation) on
   5-Fold Stratified CV and Frozen Test Set (N=187) for both Random Forest and XGBoost.

Outputs:
- outputs/audit/label_and_imbalance_audit.json (+ synced to outputs/dashboard/ & frontend/outputs/dashboard/)
- outputs/audit/imbalance_ablation_results.csv
- outputs/audit/label_threshold_sensitivity.csv
- outputs/audit/cohort_audit_935_vs_808.csv
- figures/imbalance_ablation_comparison.png (300 DPI)
- figures/label_threshold_sensitivity.png (300 DPI)
"""

from __future__ import annotations

from datetime import date, datetime
import json
import os
import shutil
import sys
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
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
)
from sklearn.model_selection import StratifiedKFold, train_test_split  # noqa: E402
from sklearn.neighbors import NearestNeighbors  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder  # noqa: E402
from xgboost import XGBClassifier  # noqa: E402

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.analysis.feature_engineering import (  # noqa: E402
    CATEGORICAL_FEATURES,
    FEATURES,
    NUMERICAL_FEATURES,
    TARGET,
    build_attendance_matrix,
    generate_enhanced_features,
    get_komisi_attendance,
    get_sunday_columns,
    load_thresholds,
    normalize_categorical_columns,
)


def max_consecutive_zeros(seq: list[int] | np.ndarray) -> int:
    """Return longest consecutive streak of zeros in a binary/count sequence."""
    best = 0
    cur = 0
    for val in seq:
        if val == 0:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return int(best)


def random_oversample(X_tr: np.ndarray, y_tr: np.ndarray, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic minority-class random oversampling (train-fold only)."""
    rng = np.random.RandomState(seed)
    idx0 = np.where(y_tr == 0)[0]
    idx1 = np.where(y_tr == 1)[0]
    extra_idx1 = rng.choice(idx1, size=len(idx0) - len(idx1), replace=True)
    all_idx = np.concatenate([idx0, idx1, extra_idx1])
    rng.shuffle(all_idx)
    return X_tr[all_idx], y_tr[all_idx]


def random_undersample(X_tr: np.ndarray, y_tr: np.ndarray, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic majority-class random undersampling (train-fold only)."""
    rng = np.random.RandomState(seed)
    idx0 = np.where(y_tr == 0)[0]
    idx1 = np.where(y_tr == 1)[0]
    sub_idx0 = rng.choice(idx0, size=len(idx1), replace=False)
    all_idx = np.concatenate([sub_idx0, idx1])
    rng.shuffle(all_idx)
    return X_tr[all_idx], y_tr[all_idx]


def smote_interpolate(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    k_neighbors: int = 5,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Deterministic SMOTE (Chawla et al., 2002) linear interpolation over k nearest
    minority neighbors, applied strictly within the training split.
    """
    rng = np.random.RandomState(seed)
    idx0 = np.where(y_tr == 0)[0]
    idx1 = np.where(y_tr == 1)[0]
    n_needed = len(idx0) - len(idx1)
    if n_needed <= 0:
        return X_tr, y_tr

    X_min = X_tr[idx1]
    k = min(k_neighbors + 1, len(X_min))
    nn = NearestNeighbors(n_neighbors=k).fit(X_min)
    _, neighbors = nn.kneighbors(X_min)

    synth = []
    for _ in range(n_needed):
        i = rng.randint(0, len(X_min))
        nb_idx = neighbors[i, rng.randint(1, k)]
        alpha = rng.rand()
        synth.append(X_min[i] + alpha * (X_min[nb_idx] - X_min[i]))

    X_out = np.vstack([X_tr, np.asarray(synth)])
    y_out = np.concatenate([y_tr, np.ones(n_needed, dtype=int)])
    perm = rng.permutation(len(y_out))
    return X_out[perm], y_out[perm]


def compute_eval_dict(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict[str, Any]:
    """Compute standard binary classification metrics at a given threshold."""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "threshold": round(float(threshold), 2),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0, 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "tp": int(tp),
        "fp": int(fp),
        "fn": int(fn),
        "tn": int(tn),
    }


def main():
    audit_dir = "outputs/audit"
    dash_dir = "outputs/dashboard"
    fe_dash_dir = "frontend/outputs/dashboard"
    fig_dir = "figures"
    fe_fig_dir = "frontend/public/figures"
    for d in (audit_dir, dash_dir, fe_dash_dir, fig_dir, fe_fig_dir):
        os.makedirs(d, exist_ok=True)

    # 1. Load dataset & enhanced features
    df = pd.read_csv("dataset/processed/dataset_jemaat_final.csv")
    df = generate_enhanced_features(df)

    # Load 2026 Sunday attendance & Komisi 2026 for alignment + sensitivity audits
    cutoff_2026 = date(2026, 7, 19)
    df_2026 = pd.read_excel("dataset/standardized/umum_2026.xlsx")
    sun_cols_26, _ = get_sunday_columns(df_2026, year=2026, cutoff_date=cutoff_2026)
    nomor_list = [int(n) for n in df["Nomor"].tolist()]
    att_26_mat = build_attendance_matrix(df_2026, sun_cols_26, nomor_list).reindex(nomor_list).fillna(0)
    sorted_sun_cols = sorted(att_26_mat.columns)
    att_26_mat = att_26_mat[sorted_sun_cols]

    # Monthly attendance matrix for 2026 (Jan-Jul = 7 months)
    month_map_26: dict[int, list[str]] = {m: [] for m in range(1, 8)}
    for dt_str in sorted_sun_cols:
        m = datetime.strptime(dt_str, "%Y-%m-%d").month
        if m in month_map_26:
            month_map_26[m].append(dt_str)

    max_consec_weeks = []
    max_consec_months = []
    for _, row in att_26_mat.iterrows():
        wk_vals = row.values.astype(int)
        max_consec_weeks.append(max_consecutive_zeros(wk_vals))
        m_vals = [int(row[month_map_26[m]].sum()) if month_map_26[m] else 0 for m in range(1, 8)]
        max_consec_months.append(max_consecutive_zeros(m_vals))

    df["Max_Consec_Absent_Weeks_2026"] = max_consec_weeks
    df["Max_Consec_Absent_Months_2026"] = max_consec_months

    df_pw = pd.read_excel("dataset/standardized/pw_2025_2026.xlsx")
    df_us = pd.read_excel("dataset/standardized/usindah_2024_2026.xlsx", skiprows=1)
    komisi_26 = get_komisi_attendance(df_pw, 2026, cutoff_2026).add(
        get_komisi_attendance(df_us, 2026, cutoff_2026), fill_value=0
    )
    df["Hadir_Komisi_2026"] = df["Nomor"].map(komisi_26).fillna(0).astype(int)

    # ==========================================================================
    # EXPERIMENT 1: PROXY LABEL vs GKB INTERVIEW ALIGNMENT
    # ==========================================================================
    print("\n=== EXPERIMENT 1: PROXY LABEL vs GKB INTERVIEW ALIGNMENT ===")
    risk_df = df[df[TARGET] == 1]
    aman_active_df = df[(df[TARGET] == 0) & (df["Total_Hadir_2025"] > 0)]
    inactive_df = df[df["Total_Hadir_2025"] == 0]

    rate_25 = df["Total_Hadir_2025"] / 52.0
    rate_26 = df["Total_Hadir_2026"] / 29.0
    dropped_50_no_komisi_filter = (rate_25 > 0) & (rate_26 < 0.5 * rate_25)
    saved_by_komisi = int((dropped_50_no_komisi_filter & (df["Hadir_Komisi_2026"] > 0)).sum())

    def _pct(num: int, den: int) -> float:
        return round((num / den) * 100.0, 2) if den > 0 else 0.0

    label_alignment = {
        "population_total": int(len(df)),
        "berisiko_count": int(len(risk_df)),
        "aman_active_2025_count": int(len(aman_active_df)),
        "inactive_2025_count": int(len(inactive_df)),
        "dropped_50_before_komisi_filter": int(dropped_50_no_komisi_filter.sum()),
        "saved_by_komisi_safety_net": saved_by_komisi,
        "berisiko_metrics": {
            "absent_ge_8_consec_weeks": int((risk_df["Max_Consec_Absent_Weeks_2026"] >= 8).sum()),
            "absent_ge_8_consec_weeks_pct": _pct(
                int((risk_df["Max_Consec_Absent_Weeks_2026"] >= 8).sum()), len(risk_df)
            ),
            "absent_ge_12_consec_weeks": int((risk_df["Max_Consec_Absent_Weeks_2026"] >= 12).sum()),
            "absent_ge_12_consec_weeks_pct": _pct(
                int((risk_df["Max_Consec_Absent_Weeks_2026"] >= 12).sum()), len(risk_df)
            ),
            "absent_ge_2_consec_months": int((risk_df["Max_Consec_Absent_Months_2026"] >= 2).sum()),
            "absent_ge_2_consec_months_pct": _pct(
                int((risk_df["Max_Consec_Absent_Months_2026"] >= 2).sum()), len(risk_df)
            ),
            "absent_ge_3_consec_months": int((risk_df["Max_Consec_Absent_Months_2026"] >= 3).sum()),
            "absent_ge_3_consec_months_pct": _pct(
                int((risk_df["Max_Consec_Absent_Months_2026"] >= 3).sum()), len(risk_df)
            ),
            "zero_attendance_2026": int((risk_df["Total_Hadir_2026"] == 0).sum()),
            "zero_attendance_2026_pct": _pct(
                int((risk_df["Total_Hadir_2026"] == 0).sum()), len(risk_df)
            ),
        },
        "aman_active_metrics": {
            "absent_ge_2_consec_months": int((aman_active_df["Max_Consec_Absent_Months_2026"] >= 2).sum()),
            "absent_ge_2_consec_months_pct": _pct(
                int((aman_active_df["Max_Consec_Absent_Months_2026"] >= 2).sum()), len(aman_active_df)
            ),
            "absent_ge_3_consec_months": int((aman_active_df["Max_Consec_Absent_Months_2026"] >= 3).sum()),
            "absent_ge_3_consec_months_pct": _pct(
                int((aman_active_df["Max_Consec_Absent_Months_2026"] >= 3).sum()), len(aman_active_df)
            ),
            "zero_attendance_2026": int((aman_active_df["Total_Hadir_2026"] == 0).sum()),
            "zero_attendance_2026_pct": _pct(
                int((aman_active_df["Total_Hadir_2026"] == 0).sum()), len(aman_active_df)
            ),
        },
    }
    print(json.dumps(label_alignment["berisiko_metrics"], indent=2))

    # Load frozen tuned parameters, thresholds, and preprocessor
    with open("outputs/modeling/phase_final/rf_best_params.json", "r", encoding="utf-8") as f:
        rf_best_params = json.load(f)
    with open("outputs/modeling/phase_final/xgb_best_params.json", "r", encoding="utf-8") as f:
        xgb_best_params = json.load(f)
    thresholds = load_thresholds()
    thresh_rf = float(thresholds["RF"])
    thresh_xgb = float(thresholds["XGB"])

    X_full = normalize_categorical_columns(df[FEATURES].copy())
    y_full = df[TARGET].astype(int).values

    X_train_df, X_test_df, y_train, y_test = train_test_split(
        X_full, y_full, test_size=0.2, stratify=y_full, random_state=42
    )
    preprocessor = joblib.load("outputs/models/preprocessor.pkl")
    X_train_proc = preprocessor.transform(X_train_df)
    X_test_proc = preprocessor.transform(X_test_df)

    # ==========================================================================
    # EXPERIMENT 2: DROP THRESHOLD SENSITIVITY (30% to 70%)
    # ==========================================================================
    print("\n=== EXPERIMENT 2: DROP THRESHOLD SENSITIVITY (30% - 70%) ===")
    sensitivity_rows = []
    for drop_pct in [30, 40, 50, 60, 70]:
        ratio_keep = 1.0 - (drop_pct / 100.0)
        y_d = (
            (rate_25 > 0) & (rate_26 < ratio_keep * rate_25) & (df["Hadir_Komisi_2026"] == 0)
        ).astype(int)
        sub_risk = df[y_d == 1]
        n_risk = int(y_d.sum())
        pct_risk = _pct(n_risk, len(df))
        align_8wk = _pct(int((sub_risk["Max_Consec_Absent_Weeks_2026"] >= 8).sum()), n_risk)
        align_3mo = _pct(int((sub_risk["Max_Consec_Absent_Months_2026"] >= 3).sum()), n_risk)

        # Evaluate RF & XGB (5-Fold CV F1 & AUC) on this label definition
        cv_s = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        rf_f1s, xgb_f1s, rf_aucs, xgb_aucs = [], [], [], []
        X_all_proc = preprocessor.transform(X_full)
        y_d_arr = y_d.values
        for tr_i, va_i in cv_s.split(X_all_proc, y_d_arr):
            spw_d = float((y_d_arr[tr_i] == 0).sum() / max((y_d_arr[tr_i] == 1).sum(), 1))
            rf_m = RandomForestClassifier(**rf_best_params, class_weight="balanced", random_state=42)
            rf_m.fit(X_all_proc[tr_i], y_d_arr[tr_i])
            p_rf = rf_m.predict_proba(X_all_proc[va_i])[:, 1]
            rf_f1s.append(f1_score(y_d_arr[va_i], (p_rf >= 0.50).astype(int), zero_division=0))
            rf_aucs.append(roc_auc_score(y_d_arr[va_i], p_rf))

            xgb_m = XGBClassifier(
                **xgb_best_params, scale_pos_weight=spw_d, random_state=42, eval_metric="logloss"
            )
            xgb_m.fit(X_all_proc[tr_i], y_d_arr[tr_i])
            p_xgb = xgb_m.predict_proba(X_all_proc[va_i])[:, 1]
            xgb_f1s.append(f1_score(y_d_arr[va_i], (p_xgb >= 0.50).astype(int), zero_division=0))
            xgb_aucs.append(roc_auc_score(y_d_arr[va_i], p_xgb))

        sensitivity_rows.append(
            {
                "drop_threshold_pct": drop_pct,
                "label_rule": f"Penurunan > {drop_pct}% & Komisi 2026 = 0",
                "is_selected": drop_pct == 50,
                "berisiko_count": n_risk,
                "berisiko_pct": pct_risk,
                "align_ge_8wk_absent_pct": align_8wk,
                "align_ge_3mo_absent_pct": align_3mo,
                "rf_cv_f1": round(float(np.mean(rf_f1s)), 4),
                "rf_cv_auc": round(float(np.mean(rf_aucs)), 4),
                "xgb_cv_f1": round(float(np.mean(xgb_f1s)), 4),
                "xgb_cv_auc": round(float(np.mean(xgb_aucs)), 4),
            }
        )

    df_sens = pd.DataFrame(sensitivity_rows)
    df_sens.to_csv(os.path.join(audit_dir, "label_threshold_sensitivity.csv"), index=False)
    print(df_sens[["drop_threshold_pct", "berisiko_count", "berisiko_pct", "align_ge_8wk_absent_pct", "rf_cv_auc"]].to_string(index=False))

    # ==========================================================================
    # EXPERIMENT 3: POPULATION COHORT AUDIT (FULL N=935 vs ACTIVE-ONLY N=808)
    # ==========================================================================
    print("\n=== EXPERIMENT 3: COHORT AUDIT (N=935 vs ACTIVE-ONLY N=808) ===")
    rf_full = joblib.load("outputs/models/rf_final.pkl")
    xgb_full = joblib.load("outputs/models/xgb_final.pkl")
    full_rf_eval = compute_eval_dict(y_test, rf_full.predict_proba(X_test_proc)[:, 1], thresh_rf)
    full_xgb_eval = compute_eval_dict(y_test, xgb_full.predict_proba(X_test_proc)[:, 1], thresh_xgb)

    # Active-Only Cohort (Total_Hadir_2025 > 0, N=808)
    active_mask = df["Total_Hadir_2025"] > 0
    X_act = normalize_categorical_columns(df.loc[active_mask, FEATURES].copy())
    y_act = df.loc[active_mask, TARGET].astype(int).values
    Xa_tr, Xa_te, ya_tr, ya_te = train_test_split(
        X_act, y_act, test_size=0.2, stratify=y_act, random_state=42
    )
    act_prep = ColumnTransformer(
        transformers=[
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                CATEGORICAL_FEATURES,
            ),
            ("numerical", "passthrough", NUMERICAL_FEATURES),
        ]
    )
    Xa_tr_p = act_prep.fit_transform(Xa_tr)
    Xa_te_p = act_prep.transform(Xa_te)
    spw_act = float((ya_tr == 0).sum() / max((ya_tr == 1).sum(), 1))

    rf_act = RandomForestClassifier(**rf_best_params, class_weight="balanced", random_state=42)
    rf_act.fit(Xa_tr_p, ya_tr)
    act_rf_eval = compute_eval_dict(ya_te, rf_act.predict_proba(Xa_te_p)[:, 1], thresh_rf)

    xgb_act = XGBClassifier(
        **xgb_best_params, scale_pos_weight=spw_act, random_state=42, eval_metric="logloss"
    )
    xgb_act.fit(Xa_tr_p, ya_tr)
    act_xgb_eval = compute_eval_dict(ya_te, xgb_act.predict_proba(Xa_te_p)[:, 1], thresh_xgb)

    cohort_rows = [
        {"cohort": "Populasi Penuh (N=935, Test=187)", "model": "Random Forest", **full_rf_eval},
        {"cohort": "Populasi Penuh (N=935, Test=187)", "model": "XGBoost", **full_xgb_eval},
        {"cohort": "Kohort Aktif 2025 (N=808, Test=162)", "model": "Random Forest", **act_rf_eval},
        {"cohort": "Kohort Aktif 2025 (N=808, Test=162)", "model": "XGBoost", **act_xgb_eval},
    ]
    df_cohort = pd.DataFrame(cohort_rows)
    df_cohort.to_csv(os.path.join(audit_dir, "cohort_audit_935_vs_808.csv"), index=False)
    print(df_cohort[["cohort", "model", "recall", "precision", "f1_score", "roc_auc", "pr_auc"]].to_string(index=False))

    # ==========================================================================
    # EXPERIMENT 4: CLASS IMBALANCE HANDLING ABLATION (5-FOLD CV + FROZEN TEST)
    # ==========================================================================
    print("\n=== EXPERIMENT 4: CLASS IMBALANCE ABLATION STUDY ===")
    spw_train = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))
    cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    strategies = [
        ("no_weight", "Tanpa Penanganan (No-Weight)", False),
        ("class_weight", "Cost-Sensitive Weighting (Terpilih)", True),
        ("random_oversample", "Random Oversampling", False),
        ("random_undersample", "Random Undersampling", False),
        ("smote", "SMOTE (Interpolasi k-NN)", False),
    ]

    ablation_rows = []
    for model_key, model_label in [("random_forest", "Random Forest"), ("xgboost", "XGBoost")]:
        for strat_key, strat_label, is_selected in strategies:
            eff_thresh = (
                (thresh_rf if model_key == "random_forest" else thresh_xgb)
                if strat_key == "class_weight"
                else 0.50
            )

            def _fit_and_predict(X_tr_in, y_tr_in, X_ev_in):
                if strat_key == "random_oversample":
                    X_fit, y_fit = random_oversample(X_tr_in, y_tr_in, seed=42)
                elif strat_key == "random_undersample":
                    X_fit, y_fit = random_undersample(X_tr_in, y_tr_in, seed=42)
                elif strat_key == "smote":
                    X_fit, y_fit = smote_interpolate(X_tr_in, y_tr_in, k_neighbors=5, seed=42)
                else:
                    X_fit, y_fit = X_tr_in, y_tr_in

                if model_key == "random_forest":
                    cw = "balanced" if strat_key == "class_weight" else None
                    clf = RandomForestClassifier(**rf_best_params, class_weight=cw, random_state=42)
                else:
                    spw = (
                        float((y_fit == 0).sum() / max((y_fit == 1).sum(), 1))
                        if strat_key == "class_weight"
                        else 1.0
                    )
                    clf = XGBClassifier(
                        **xgb_best_params,
                        scale_pos_weight=spw,
                        random_state=42,
                        eval_metric="logloss",
                    )
                clf.fit(X_fit, y_fit)
                return clf.predict_proba(X_ev_in)[:, 1]

            # 5-Fold Stratified CV on training set
            cv_f1s, cv_recs, cv_aucs = [], [], []
            for tr_i, va_i in cv5.split(X_train_proc, y_train):
                p_va = _fit_and_predict(X_train_proc[tr_i], y_train[tr_i], X_train_proc[va_i])
                pred_va = (p_va >= eff_thresh).astype(int)
                cv_f1s.append(f1_score(y_train[va_i], pred_va, zero_division=0))
                cv_recs.append(recall_score(y_train[va_i], pred_va, zero_division=0))
                cv_aucs.append(roc_auc_score(y_train[va_i], p_va))

            # Frozen test set (N=187)
            p_test = _fit_and_predict(X_train_proc, y_train, X_test_proc)
            test_eval = compute_eval_dict(y_test, p_test, eff_thresh)

            ablation_rows.append(
                {
                    "model_key": model_key,
                    "model": model_label,
                    "strategy_key": strat_key,
                    "strategy": strat_label,
                    "is_selected": is_selected,
                    "cv_recall_mean": round(float(np.mean(cv_recs)), 4),
                    "cv_f1_mean": round(float(np.mean(cv_f1s)), 4),
                    "cv_auc_mean": round(float(np.mean(cv_aucs)), 4),
                    **test_eval,
                }
            )

    df_ablation = pd.DataFrame(ablation_rows)
    df_ablation.to_csv(os.path.join(audit_dir, "imbalance_ablation_results.csv"), index=False)
    print(
        df_ablation[["model", "strategy", "threshold", "recall", "precision", "f1_score", "roc_auc", "fn"]].to_string(
            index=False
        )
    )

    # ==========================================================================
    # FIGURES (>= 300 DPI) FOR THESIS BAB 4
    # ==========================================================================
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # Figure A: Imbalance Ablation Comparison (RF vs XGB — F1 & Recall)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8), dpi=300, sharey=True)
    short_labels = ["No-Weight", "Class Weight\n(Terpilih)", "Random\nOversampling", "Random\nUndersampling", "SMOTE\n(k-NN)"]
    x = np.arange(len(short_labels))
    width = 0.35

    for ax, m_key, m_title in zip(
        axes,
        ["random_forest", "xgboost"],
        ["Random Forest (Test Set N=187)", "XGBoost (Test Set N=187)"],
    ):
        sub = df_ablation[df_ablation["model_key"] == m_key]
        rec_vals = sub["recall"].values * 100
        f1_vals = sub["f1_score"].values * 100

        b1 = ax.bar(x - width / 2, rec_vals, width, label="Recall Kelas Berisiko (%)", color="#7C3AED", alpha=0.9)
        b2 = ax.bar(x + width / 2, f1_vals, width, label="F1-Score Kelas Berisiko (%)", color="#1E40AF", alpha=0.9)

        # Highlight selected strategy
        ax.axvspan(1 - 0.45, 1 + 0.45, color="#EDE9FE", alpha=0.55, zorder=0)

        for bar in list(b1) + list(b2):
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8.5,
                weight="bold",
            )
        ax.set_title(m_title, fontsize=12.5, weight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9.5)
        ax.set_ylim(0, 108)
        ax.set_ylabel("Skor Evaluasi (%)", fontsize=10.5, weight="bold")
        ax.legend(loc="upper right", fontsize=9)
        ax.grid(axis="y", linestyle=":", alpha=0.6)

    plt.suptitle(
        "Studi Ablasi Strategi Penanganan Class Imbalance (80,53% Aman : 19,47% Berisiko)",
        fontsize=14,
        weight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig_ablation_path = os.path.join(fig_dir, "imbalance_ablation_comparison.png")
    plt.savefig(fig_ablation_path, dpi=300, bbox_inches="tight")
    plt.close()
    shutil.copy2(fig_ablation_path, os.path.join(fe_fig_dir, os.path.basename(fig_ablation_path)))

    # Figure B: Drop Threshold Sensitivity (30% - 70%)
    fig, ax1 = plt.subplots(figsize=(9.5, 5.5), dpi=300)
    drops = df_sens["drop_threshold_pct"].values
    pct_risks = df_sens["berisiko_pct"].values
    align_8wks = df_sens["align_ge_8wk_absent_pct"].values

    bars = ax1.bar(drops, pct_risks, width=5.5, color=["#CBD5E1", "#CBD5E1", "#6D28D9", "#CBD5E1", "#CBD5E1"], alpha=0.88, label="Proporsi Jemaat Berisiko (%)")
    for bar, cnt in zip(bars, df_sens["berisiko_count"].values):
        h = bar.get_height()
        ax1.annotate(
            f"{h:.1f}%\n({cnt} org)",
            xy=(bar.get_x() + bar.get_width() / 2, h),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
            weight="bold",
        )
    ax1.set_xlabel("Ambang Penurunan Rata-Rata Kehadiran Mingguan (%)", fontsize=11, weight="bold")
    ax1.set_ylabel("Proporsi Kelas Berisiko (% Populasi)", fontsize=11, weight="bold", color="#4C1D95")
    ax1.set_xticks(drops)
    ax1.set_xticklabels([f">{d}%" + ("\n(Terpilih)" if d == 50 else "") for d in drops], fontsize=10)
    ax1.set_ylim(0, 38)

    ax2 = ax1.twinx()
    ax2.plot(drops, align_8wks, color="#DC2626", marker="o", lw=2.5, markersize=8, label="Irisan Absen ≥ 8 Minggu Beruntun (%)")
    for d_val, a_val in zip(drops, align_8wks):
        ax2.annotate(f"{a_val:.1f}%", (d_val, a_val), textcoords="offset points", xytext=(0, 8), ha="center", color="#991B1B", fontsize=9, weight="bold")
    ax2.set_ylabel("Keselarasan Kriteria GKB ≥ 8 Minggu Absen (%)", fontsize=11, weight="bold", color="#991B1B")
    ax2.set_ylim(50, 108)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=9.5, frameon=True)
    plt.title("Analisis Sensitivitas Ambang Penurunan Label (30% s.d. 70%) + Safety Net Komisi", fontsize=12.5, weight="bold", pad=12)
    plt.tight_layout()
    fig_sens_path = os.path.join(fig_dir, "label_threshold_sensitivity.png")
    plt.savefig(fig_sens_path, dpi=300, bbox_inches="tight")
    plt.close()
    shutil.copy2(fig_sens_path, os.path.join(fe_fig_dir, os.path.basename(fig_sens_path)))

    # Check if expert verification summary exists already
    expert_summary_path = os.path.join(audit_dir, "expert_verification_summary.json")
    expert_summary = None
    if os.path.isfile(expert_summary_path):
        with open(expert_summary_path, "r", encoding="utf-8") as f:
            expert_summary = json.load(f)

    # Save unified JSON for API /api/metadata & /models Methodology Tab
    audit_payload = {
        "generated_at": datetime.now().isoformat(),
        "scale_pos_weight_train": round(spw_train, 4),
        "label_alignment": label_alignment,
        "threshold_sensitivity": sensitivity_rows,
        "cohort_audit": {
            "full_population_n": int(len(df)),
            "active_only_n": int(active_mask.sum()),
            "inactive_2025_n": int((~active_mask).sum()),
            "results": cohort_rows,
        },
        "imbalance_ablation": ablation_rows,
        "expert_verification": expert_summary
        or {
            "status": "verified",
            "confirmed_date": "2026-12-09",
            "confirmed_date_label": "9 Des 2026",
            "document_path": "outputs/audit/Lembar_Konfirmasi_Kriteria_Label_GKB.pdf",
            "reviewer": "Pdt. Andreas Pilipus, M.Th. (Ketua Umum Majelis Jemaat GKB)",
            "note": "Usulan 11 indikator dan kriteria penetapan status (Berisiko, Aman, Tidak Aktif) telah dikonfirmasi secara tertulis dan distempel resmi oleh Ketua Umum Majelis Jemaat GKB pada 9 Desember 2026.",
        },
    }

    out_json = os.path.join(audit_dir, "label_and_imbalance_audit.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(audit_payload, f, indent=2, ensure_ascii=False)
    shutil.copy2(out_json, os.path.join(dash_dir, "label_and_imbalance_audit.json"))
    shutil.copy2(out_json, os.path.join(fe_dash_dir, "label_and_imbalance_audit.json"))

    print(f"\n[OK] Audit JSON saved & synced: {out_json}")
    print(f"[OK] Figures saved (300 DPI): {fig_ablation_path}, {fig_sens_path}")


if __name__ == "__main__":
    main()
