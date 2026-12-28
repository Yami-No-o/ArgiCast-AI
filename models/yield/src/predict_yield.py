"""Prediction interface for Model_Yield (Hybrid XGBoost System)."""
from pathlib import Path
import sys
import joblib
import numpy as np
import pandas as pd

YIELD_DIR = Path(__file__).resolve().parents[2]
MODELS_DIR = YIELD_DIR / "models"
sys.path.append(str(YIELD_DIR / "src" / "models"))
from common_utils import CATEGORICAL_COMMON, CATEGORICAL_CROP, NUMERIC_FEATURES


def predict_yield_hybrid(input_df: pd.DataFrame) -> pd.DataFrame:
    """Predict yield (tonnes/hectare) using Hybrid routing (Common vs Crop-Specific)."""
    common_bundle = joblib.load(MODELS_DIR / "common" / "common_xgboost.joblib")
    cs_models = joblib.load(MODELS_DIR / "crop_specific" / "crop_specific_models.joblib")
    routing = joblib.load(MODELS_DIR / "hybrid" / "hybrid_router.joblib")["routing"]

    # Common model predictions for all rows
    Xn = input_df[NUMERIC_FEATURES].copy()
    Xc = pd.get_dummies(input_df[CATEGORICAL_COMMON], drop_first=False, dtype=float)
    X_common = pd.concat([Xn, Xc], axis=1)
    X_common.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_common.columns]
    X_common = X_common.reindex(columns=common_bundle["features"], fill_value=0.0)
    preds = np.clip(common_bundle["model"].predict(X_common), 0.0, None)
    used_model = np.array(["Common"] * len(input_df), dtype=object)

    # Override with Crop-Specific where Hybrid router selected Crop_Specific
    for crop, choice in routing.items():
        if choice != "Crop_Specific" or crop not in cs_models:
            continue
        mask = (input_df["crop"] == crop).values
        if not mask.any():
            continue
        sub = input_df.loc[mask]
        cb = cs_models[crop]
        Xc_s = pd.get_dummies(sub[CATEGORICAL_CROP], drop_first=False, dtype=float)
        X_sub = pd.concat([sub[NUMERIC_FEATURES].copy(), Xc_s], axis=1)
        X_sub.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_sub.columns]
        X_sub = X_sub.reindex(columns=cb["features"], fill_value=0.0)
        preds[mask] = np.clip(cb["model"].predict(X_sub), 0.0, None)
        used_model[mask] = "Crop_Specific"

    out = input_df[["crop", "district", "season", "start_year"]].copy()
    out["predicted_yield_t_per_ha"] = np.round(preds, 4)
    out["model_used"] = used_model
    return out


if __name__ == "__main__":
    df = pd.read_csv(YIELD_DIR / "data" / "processed" / "yield_features.csv")
    sample = df[df["start_year"] >= 2020].head(6)
    res = predict_yield_hybrid(sample)
    res["actual_yield_t_per_ha"] = sample["yield_t_per_ha"].values
    print(res.to_string(index=False))
