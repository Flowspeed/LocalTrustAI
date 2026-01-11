"""
EXPLAINABILITY ENGINE - "WHY DID THE MODEL SAY THAT?"
This module provides a unified interface to explain predictions from different model types.

Strategy:
1.  **Linear Models**: Use coefficients (`coef_`). The most rigorous explanation.
    "Salary contributed +5 to score, Age contributed -2".
2.  **Tree Models**: Use feature importance (`feature_importances_`).
    "Salary was 80% important for the decision structure".
3.  **Fallback**: Use input magnitude.
    "Salary was the largest number in the input, so it probably mattered." (Heuristic).

These explanations are "Local" (per-prediction) whenever possible.
"""

from typing import Any, Dict, List, Tuple
import numpy as np

def _sorted_top(d: Dict[str, float], k: int = 8) -> List[Tuple[str, float]]:
    """Helper to sort dictionary by absolute value and return top K items."""
    return sorted(d.items(), key=lambda x: abs(x[1]), reverse=True)[:k]

def explain(model: Any, feature_names: List[str], x: np.ndarray) -> Dict[str, Any]:
    """
    Generates an explanation for a specific prediction `x`.
    
    Args:
        model: The trained scikit-learn model object.
        feature_names: List of strings e.g. ["age", "income", "debt"].
        x: The input vector (1, n_features) used for inference.
    
    Returns:
        Dict identifying the method used and the top influential features.
    """
    # x shape: (1, n_features)
    out: Dict[str, Any] = {"method": "fallback", "top_features": []}

    if hasattr(model, "coef_"):
        # -----------------------------------------------------------------
        # CASE 1: Linear / Logistic Integration (best transparency)
        # Contribution = Coefficient * FeatureValue
        # -----------------------------------------------------------------
        coef = np.array(model.coef_)
        if coef.ndim == 2:
            coef = coef[0]
        contrib = (coef * x[0]).astype(float)
        d = {feature_names[i]: float(contrib[i]) for i in range(len(feature_names))}
        out["method"] = "linear_contrib"
        out["top_features"] = [{"feature": k, "contribution": v} for k, v in _sorted_top(d)]
        out["note"] = "Local contribution (coef * value). Positive pushes to class 1, negative to class 0."
        return out

    if hasattr(model, "feature_importances_"):
        # -----------------------------------------------------------------
        # CASE 2: Tree-based models (Random Forest, Decision Tree)
        # -----------------------------------------------------------------
        fi = np.array(getattr(model, "feature_importances_")).astype(float)
        d = {feature_names[i]: float(fi[i]) for i in range(len(feature_names))}
        out["method"] = "tree_global_importance"
        out["top_features"] = [{"feature": k, "importance": v} for k, v in _sorted_top(d)]
        out["note"] = "Global importance, not per-sample."
        return out

    # -----------------------------------------------------------------
    # CASE 3: Fallback (Black Box)
    # Simply report which input number was largest. Poor explanation, but better than nothing.
    # -----------------------------------------------------------------
    mags = np.abs(x[0]).astype(float)
    d = {feature_names[i]: float(mags[i]) for i in range(len(feature_names))}
    out["method"] = "input_magnitude_fallback"
    out["top_features"] = [{"feature": k, "magnitude": v} for k, v in _sorted_top(d)]
    out["note"] = "Fallback. Shows which inputs were largest by absolute value."
    return out
