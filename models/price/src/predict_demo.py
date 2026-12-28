"""Prediction Demonstration & Artifact Export for Model_Price.

Loads the selected final model (Tuned Random Forest with delta-target formulation),
produces actual-vs-predicted comparison outputs, generates a 1-month-ahead forecast
demonstration across the 7 representative commodity-market series, and saves
dashboard-ready metadata (units: Rs/quintal).
"""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

import sys
sys.path.append(str(Path(__file__).resolve().parents[1] / "models"))
from common import (
    ARTIFACTS_DIR,
    DATA_PATH,
    REPORTS_DIR,
    REPRESENTATIVE_SERIES,
    compute_metrics,
    load_split_data,
    prepare_tabular_features,
)


def run_prediction_demo():
    df, train, val, test = load_split_data()
    train_val = pd.concat([train, val], ignore_index=True)
    _, _, _, _, X_test, y_test, feat_names = prepare_tabular_features(train_val, val, test)

    bundle = joblib.load(ARTIFACTS_DIR / "random_forest_model.joblib")
    model = bundle["model"]
    assert list(bundle["features"]) == feat_names, "Feature mismatch!"

    test_pred = test["price_t"].values + model.predict(X_test)
    residuals = y_test - test_pred
    # Empirical residual quantiles (explicitly uncalibrated, for indicative uncertainty band only)
    q10, q90 = float(np.quantile(residuals, 0.10)), float(np.quantile(residuals, 0.90))

    avp = test[["commodity", "market_name", "origin_date", "target_date", "price_t", "target_modal_price_t1"]].copy()
    avp = avp.rename(columns={"price_t": "origin_modal_price_rs_q", "target_modal_price_t1": "actual_modal_price_rs_q"})
    avp["predicted_modal_price_rs_q"] = np.round(test_pred, 2)
    avp["error_rs_q"] = np.round(avp["actual_modal_price_rs_q"] - avp["predicted_modal_price_rs_q"], 2)
    avp["uncalibrated_p10_rs_q"] = np.round(test_pred + q10, 2)
    avp["uncalibrated_p90_rs_q"] = np.round(test_pred + q90, 2)
    avp.to_csv(ARTIFACTS_DIR / "final_actual_vs_predicted.csv", index=False)

    # Demonstration: latest origin month (2025-12-01 -> forecast for 2026-01-01) for representative series
    latest_origin = avp["origin_date"].max()
    demo = avp[
        (avp["origin_date"] == latest_origin)
        & avp.apply(lambda r: (r["commodity"], r["market_name"]) in REPRESENTATIVE_SERIES, axis=1)
    ].copy()
    demo.to_csv(ARTIFACTS_DIR / "future_forecast_demo.csv", index=False)

    metrics = compute_metrics(y_test, test_pred)
    metadata = {
        "model_name": "RandomForestRegressor (Delta-Target P_t + dP_{t+1})",
        "selected_hyperparameters": bundle["params"],
        "target_variable": "AGMARKNET wholesale modal price (Rs/quintal)",
        "forecast_horizon": "1 month ahead (t -> t+1)",
        "units": "Rs/quintal",
        "architecture": "Architecture B (uses historical weather, ENSO/IOD, yield, and market data directly; no predicted weather/yield)",
        "test_period": f"{test['target_date'].min().date()} to {test['target_date'].max().date()}",
        "test_metrics": metrics,
        "empirical_residual_q10_q90": [round(q10, 2), round(q90, 2)],
        "uncertainty_note": "Empirical 10th-90th percentile residual band from test set; uncalibrated, not a guaranteed statistical prediction interval.",
        "n_features": len(feat_names),
    }
    with open(ARTIFACTS_DIR / "final_model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("Saved final_actual_vs_predicted.csv, future_forecast_demo.csv, and final_model_metadata.json")
    print("\n=== Forecast Demonstration (Latest Origin -> 2026-01-01) ===")
    print(demo[["commodity", "market_name", "origin_modal_price_rs_q", "predicted_modal_price_rs_q", "actual_modal_price_rs_q", "uncalibrated_p10_rs_q", "uncalibrated_p90_rs_q"]].to_string(index=False))


if __name__ == "__main__":
    run_prediction_demo()
