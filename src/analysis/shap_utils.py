"""
SHAP Utility Module for Random Forest and XGBoost.
Handles TreeExplainer initialization, base_score string-patching for XGBoost 3.x,
and standardizes Explanation object creation for both models.
"""

import builtins
import numpy as np
import shap


def patch_shap_for_xgboost():
    """Patch float parsing in shap._tree for XGBoost 3.x string format '[5E-1]'."""
    old_float = builtins.float

    def patched_float(x):
        if isinstance(x, str) and (x.startswith("[") or x.endswith("]")):
            return old_float(x.strip("[]"))
        return old_float(x)

    shap.explainers._tree.float = patched_float


def get_rf_explainer(rf_model):
    """Create SHAP TreeExplainer for Random Forest."""
    return shap.TreeExplainer(rf_model)


def get_xgb_explainer(xgb_model):
    """Create SHAP TreeExplainer for XGBoost with booster compatibility."""
    patch_shap_for_xgboost()
    booster = xgb_model.get_booster() if hasattr(xgb_model, "get_booster") else xgb_model
    return shap.TreeExplainer(booster)


def build_explanation(model_name: str, shap_values: np.ndarray, explainer, x_data: np.ndarray, feature_names):
    """
    Construct a unified shap.Explanation object for local plotting.

    Args:
        model_name: 'RF' or 'XGB'
        shap_values: 1D array of SHAP values for class 1 (Berisiko)
        explainer: TreeExplainer instance
        x_data: 1D processed feature values for the single sample
        feature_names: List of feature names
    """
    if model_name.upper() == "RF":
        base_val = explainer.expected_value[1] if isinstance(explainer.expected_value, (list, np.ndarray)) else explainer.expected_value
        vals = shap_values[:, 1] if len(shap_values.shape) == 2 else shap_values
    else:
        base_val = explainer.expected_value[0] if isinstance(explainer.expected_value, (list, np.ndarray)) else explainer.expected_value
        vals = shap_values

    return shap.Explanation(
        values=vals,
        base_values=base_val,
        data=x_data,
        feature_names=feature_names
    )
