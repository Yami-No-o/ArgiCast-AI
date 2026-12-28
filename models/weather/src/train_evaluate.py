"""
ArgiCast AI — Weather Module: Training, Tuning, Evaluation & Serialization
==========================================================================
Compares Persistence & Climatology baselines against three candidate ML
algorithms (Random Forest, XGBoost, SVR) for one-month-ahead forecasting of:
    1. Monthly accumulated rainfall (rainfall_mm, mm/month)
    2. Monthly mean daily maximum temperature (max_temp_c, °C)
    3. Monthly mean daily minimum temperature (min_temp_c, °C)

Methodology:
- Strict chronological split: 70% Train (294) / 15% Val (63) / 15% Test (63)
- Time-aware hyperparameter tuning via TimeSeriesSplit(n_splits=5) on Train only
- Scalers fit strictly inside training folds / training split (zero leakage)
- Best model selected per target strictly by Validation RMSE
- Untouched Test set evaluated once for final unbiased reporting
- Artifacts serialized to models/weather/artifacts/
"""

from __future__ import annotations

import json
import pickle
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor

from features import (
    FEATURE_COLUMNS,
    REQUIRED_HISTORY_MONTHS,
    TARGET_COLUMNS,
    TARGET_UNITS,
    engineer_features,
)
from preprocessing import PROCESSED_DIR, PROJECT_ROOT

warnings.filterwarnings("ignore", category=UserWarning)

ARTIFACTS_DIR = PROJECT_ROOT / "models" / "weather" / "artifacts"
EVAL_DIR = PROJECT_ROOT / "models" / "weather" / "evaluation"

TARGET_SHORT_NAMES = {
    "rainfall_mm": "rainfall",
    "max_temp_c": "max_temp",
    "min_temp_c": "min_temp",
}

TARGET_LABELS = {
    "rainfall_mm": "Monthly Rainfall (mm/month)",
    "max_temp_c": "Monthly Mean Max Temperature (°C)",
    "min_temp_c": "Monthly Mean Min Temperature (°C)",
}

PERSISTENCE_LAG_COL = {
    "rainfall_mm": "rainfall_lag1",
    "max_temp_c": "max_temp_lag1",
    "min_temp_c": "min_temp_lag1",
}


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute MAE, RMSE, and R²."""
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(root_mean_squared_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def chronological_split(
    df: pd.DataFrame, train_frac: float = 0.70, val_frac: float = 0.15
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a time-sorted dataframe chronologically without shuffling."""
    n = len(df)
    n_train = int(round(n * train_frac))
    n_val = int(round(n * val_frac))
    train_df = df.iloc[:n_train].copy()
    val_df = df.iloc[n_train : n_train + n_val].copy()
    test_df = df.iloc[n_train + n_val :].copy()
    return train_df, val_df, test_df


def build_candidate_specs() -> Dict[str, Dict[str, Any]]:
    """Define candidate algorithms, preprocessors, and manageable tuning grids."""
    return {
        "RandomForest": {
            "preprocessor": FunctionTransformer(validate=False),
            "estimator": RandomForestRegressor(random_state=42, n_jobs=-1),
            "param_grid": {
                "model__n_estimators": [150, 300],
                "model__max_depth": [6, 10, None],
                "model__min_samples_leaf": [2, 4],
                "model__max_features": ["sqrt", 0.7],
            },
        },
        "XGBoost": {
            "preprocessor": FunctionTransformer(validate=False),
            "estimator": XGBRegressor(
                objective="reg:squarederror",
                random_state=42,
                n_jobs=-1,
                verbosity=0,
            ),
            "param_grid": {
                "model__n_estimators": [100, 200],
                "model__max_depth": [3, 5],
                "model__learning_rate": [0.03, 0.07],
                "model__subsample": [0.8, 1.0],
                "model__colsample_bytree": [0.8, 1.0],
            },
        },
        "SVR": {
            "preprocessor": StandardScaler(),
            "estimator": SVR(kernel="rbf"),
            "param_grid": {
                "model__C": [1.0, 5.0, 15.0, 50.0],
                "model__epsilon": [0.05, 0.1, 0.5],
                "model__gamma": ["scale", 0.03, 0.1],
            },
        },
    }


def generate_eda_plots(monthly_df: pd.DataFrame) -> None:
    """Create readable, publication-quality EDA plots in models/weather/evaluation/."""
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    df = monthly_df.copy()
    df["date"] = pd.to_datetime(df["date"])

    # 1. Historical time series (3 subplots)
    fig, axes = plt.subplots(3, 1, figsize=(13, 9), sharex=True)
    series_cfg = [
        ("rainfall_mm", "Karnataka Monthly Accumulated Rainfall (1990–2025)", "Rainfall (mm/month)", "#1f77b4"),
        ("max_temp_c", "Karnataka Monthly Mean Daily Max Temperature (1990–2025)", "Max Temp (°C)", "#d62728"),
        ("min_temp_c", "Karnataka Monthly Mean Daily Min Temperature (1990–2025)", "Min Temp (°C)", "#2ca02c"),
    ]
    for ax, (col, title, ylabel, color) in zip(axes, series_cfg):
        ax.plot(df["date"], df[col], color=color, linewidth=1.1)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel)
    axes[-1].set_xlabel("Year")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eda_time_series.png", dpi=150)
    plt.close(fig)

    # 2. Distributions (histograms + KDE)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    for ax, (col, _, xlabel, color) in zip(axes, series_cfg):
        sns.histplot(df[col], kde=True, bins=25, color=color, ax=ax)
        ax.set_title(f"Distribution of {col}", fontsize=11, fontweight="bold")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Month Count")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eda_distributions.png", dpi=150)
    plt.close(fig)

    # 3. Seasonal patterns (monthly boxplots)
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    for ax, (col, _, ylabel, color) in zip(axes, series_cfg):
        sns.boxplot(data=df, x="month", y=col, color=color, ax=ax)
        ax.set_title(f"Seasonal Cycle: {TARGET_LABELS[col]}", fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel)
        ax.set_xlabel("")
    axes[-1].set_xticks(range(12))
    axes[-1].set_xticklabels(month_names)
    axes[-1].set_xlabel("Calendar Month")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eda_seasonal_patterns.png", dpi=150)
    plt.close(fig)

    # 4. Year-wise variation
    yearly = df.groupby("year").agg(
        annual_rainfall_mm=("rainfall_mm", "sum"),
        mean_max_temp_c=("max_temp_c", "mean"),
        mean_min_temp_c=("min_temp_c", "mean"),
    ).reset_index()
    fig, axes = plt.subplots(3, 1, figsize=(13, 9), sharex=True)
    axes[0].bar(yearly["year"], yearly["annual_rainfall_mm"], color="#1f77b4", alpha=0.85)
    axes[0].axhline(yearly["annual_rainfall_mm"].mean(), color="black", linestyle="--", label="36-yr Mean")
    axes[0].set_title("Annual Total Rainfall in Karnataka (1990–2025)", fontweight="bold")
    axes[0].set_ylabel("Rainfall (mm/year)")
    axes[0].legend()

    axes[1].plot(yearly["year"], yearly["mean_max_temp_c"], marker="o", color="#d62728")
    axes[1].set_title("Annual Mean Daily Max Temperature (1990–2025)", fontweight="bold")
    axes[1].set_ylabel("Max Temp (°C)")

    axes[2].plot(yearly["year"], yearly["mean_min_temp_c"], marker="o", color="#2ca02c")
    axes[2].set_title("Annual Mean Daily Min Temperature (1990–2025)", fontweight="bold")
    axes[2].set_ylabel("Min Temp (°C)")
    axes[2].set_xlabel("Year")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eda_yearly_variation.png", dpi=150)
    plt.close(fig)

    # 5. Correlation heatmap
    corr_cols = ["rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]
    corr = df[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, vmin=-1, vmax=1, ax=ax)
    ax.set_title("Pearson Correlation Matrix: Weather Variables & ENSO Indices", fontweight="bold")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eda_correlation_heatmap.png", dpi=150)
    plt.close(fig)

    # 6. ENSO (ONI) vs weather anomalies (removing monthly mean to isolate interannual ENSO signal)
    anom = df.copy()
    for col in TARGET_COLUMNS:
        anom[f"{col}_anom"] = anom[col] - anom.groupby("month")[col].transform("mean")
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, (col, _, ylabel, color) in zip(axes, series_cfg):
        sns.regplot(
            data=anom,
            x="oni",
            y=f"{col}_anom",
            scatter_kws={"alpha": 0.45, "s": 22, "color": color},
            line_kws={"color": "black", "linewidth": 1.5},
            ax=ax,
        )
        r_val = anom["oni"].corr(anom[f"{col}_anom"])
        ax.set_title(f"ONI vs {col} Anomaly (r = {r_val:+.2f})", fontweight="bold")
        ax.set_xlabel("Oceanic Niño Index (ONI, °C anomaly)")
        ax.set_ylabel(f"Monthly Anomaly ({TARGET_UNITS[col]})")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eda_enso_vs_weather.png", dpi=150)
    plt.close(fig)


def generate_evaluation_plots(
    test_df: pd.DataFrame,
    test_predictions: Dict[str, np.ndarray],
    selected_models: Dict[str, str],
    all_val_metrics: Dict[str, Dict[str, Dict[str, float]]],
) -> None:
    """Create validation model comparison, test actual-vs-predicted, and residual plots."""
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # 1. Validation RMSE comparison bar chart
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, target in zip(axes, TARGET_COLUMNS):
        models_dict = all_val_metrics[target]
        names = list(models_dict.keys())
        rmses = [models_dict[m]["rmse"] for m in names]
        colors = [
            "#2ca02c" if m == selected_models[target] else ("#7f7f7f" if "Baseline" in m else "#1f77b4")
            for m in names
        ]
        bars = ax.bar(names, rmses, color=colors)
        ax.set_title(f"{TARGET_LABELS[target]}\n(Selected: {selected_models[target]})", fontsize=10, fontweight="bold")
        ax.set_ylabel(f"Validation RMSE ({TARGET_UNITS[target]})")
        ax.tick_params(axis="x", rotation=25)
        for bar, val in zip(bars, rmses):
            ax.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.2f}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eval_model_comparison.png", dpi=150)
    plt.close(fig)

    # 2. Test set Actual vs Predicted
    fig, axes = plt.subplots(3, 1, figsize=(13, 10), sharex=True)
    dates = pd.to_datetime(test_df["date"])
    for ax, target in zip(axes, TARGET_COLUMNS):
        y_true = test_df[target].values
        y_pred = test_predictions[target]
        m = compute_metrics(y_true, y_pred)
        ax.plot(dates, y_true, label="Actual", color="#1f77b4", linewidth=1.8, marker="o", markersize=3.5)
        ax.plot(dates, y_pred, label=f"Predicted ({selected_models[target]})", color="#ff7f0e", linewidth=1.8, linestyle="--")
        ax.set_title(
            f"Test Set Actual vs Predicted — {TARGET_LABELS[target]} "
            f"(MAE={m['mae']:.2f}, RMSE={m['rmse']:.2f}, R²={m['r2']:.3f})",
            fontsize=10.5,
            fontweight="bold",
        )
        ax.set_ylabel(TARGET_UNITS[target])
        ax.legend(loc="upper right")
    axes[-1].set_xlabel("Date (Untouched Test Period: 2020-10 to 2025-12)")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eval_actual_vs_predicted.png", dpi=150)
    plt.close(fig)

    # 3. Residual analysis (residuals over time + residual histogram)
    fig, axes = plt.subplots(3, 2, figsize=(14, 10))
    for i, target in enumerate(TARGET_COLUMNS):
        residuals = test_df[target].values - test_predictions[target]
        axes[i, 0].axhline(0.0, color="black", linestyle="--", linewidth=1)
        axes[i, 0].plot(dates, residuals, color="#9467bd", marker="o", markersize=3.5, linewidth=1.2)
        axes[i, 0].set_title(f"{target} — Test Residuals Over Time", fontweight="bold")
        axes[i, 0].set_ylabel(f"Actual - Pred ({TARGET_UNITS[target]})")

        sns.histplot(residuals, kde=True, bins=15, color="#9467bd", ax=axes[i, 1])
        axes[i, 1].axvline(0.0, color="black", linestyle="--", linewidth=1)
        axes[i, 1].set_title(f"{target} — Residual Distribution (mean={residuals.mean():+.2f})", fontweight="bold")
        axes[i, 1].set_xlabel(f"Residual ({TARGET_UNITS[target]})")
    axes[-1, 0].set_xlabel("Date")
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "eval_residuals.png", dpi=150)
    plt.close(fig)


def run_training_pipeline() -> Dict[str, Any]:
    """Run EDA plotting, training, tuning, evaluation, and artifact serialization."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    monthly_path = PROCESSED_DIR / "karnataka_monthly_weather.csv"
    monthly_df = pd.read_csv(monthly_path)

    # Step 1: Generate EDA figures
    generate_eda_plots(monthly_df)

    # Step 2: Leakage-free feature engineering
    feat_df = engineer_features(monthly_df)
    train_df, val_df, test_df = chronological_split(feat_df, train_frac=0.70, val_frac=0.15)

    X_train = train_df[FEATURE_COLUMNS]
    X_val = val_df[FEATURE_COLUMNS]
    X_test = test_df[FEATURE_COLUMNS]

    tscv = TimeSeriesSplit(n_splits=5)

    all_metrics: Dict[str, Any] = {
        "split_info": {
            "total_engineered_rows": int(len(feat_df)),
            "train_rows": int(len(train_df)),
            "train_range": [str(train_df["date"].min().date()), str(train_df["date"].max().date())],
            "val_rows": int(len(val_df)),
            "val_range": [str(val_df["date"].min().date()), str(val_df["date"].max().date())],
            "test_rows": int(len(test_df)),
            "test_range": [str(test_df["date"].min().date()), str(test_df["date"].max().date())],
        },
        "targets": {},
    }

    selected_models: Dict[str, str] = {}
    test_predictions: Dict[str, np.ndarray] = {}
    all_val_metrics_for_plot: Dict[str, Dict[str, Dict[str, float]]] = {}

    for target in TARGET_COLUMNS:
        print(f"\n================ TARGET: {target} ({TARGET_UNITS[target]}) ================")
        y_train = train_df[target].values
        y_val = val_df[target].values
        y_test = test_df[target].values

        # Baselines
        # 1. Persistence baseline: y_hat(T) = y(T-1)
        pers_col = PERSISTENCE_LAG_COL[target]
        pers_val_pred = val_df[pers_col].values
        pers_test_pred = test_df[pers_col].values
        pers_val_metrics = compute_metrics(y_val, pers_val_pred)
        pers_test_metrics = compute_metrics(y_test, pers_test_pred)

        # 2. Monthly Climatology baseline (fit strictly on Training set)
        clim_map = train_df.groupby("month")[target].mean().to_dict()
        clim_val_pred = val_df["month"].map(clim_map).values
        clim_test_pred = test_df["month"].map(clim_map).values
        clim_val_metrics = compute_metrics(y_val, clim_val_pred)
        clim_test_metrics = compute_metrics(y_test, clim_test_pred)

        print(f"  Persistence Baseline  | Val RMSE={pers_val_metrics['rmse']:.3f}, MAE={pers_val_metrics['mae']:.3f}, R2={pers_val_metrics['r2']:.3f}")
        print(f"  Climatology Baseline  | Val RMSE={clim_val_metrics['rmse']:.3f}, MAE={clim_val_metrics['mae']:.3f}, R2={clim_val_metrics['r2']:.3f}")

        target_results: Dict[str, Any] = {
            "units": TARGET_UNITS[target],
            "baselines": {
                "Persistence_Baseline": {"val": pers_val_metrics, "test": pers_test_metrics},
                "Climatology_Baseline": {"val": clim_val_metrics, "test": clim_test_metrics},
            },
            "candidates": {},
        }
        all_val_metrics_for_plot[target] = {
            "Persistence\nBaseline": pers_val_metrics,
            "Climatology\nBaseline": clim_val_metrics,
        }

        best_algo_name = None
        best_val_rmse = float("inf")
        best_pipeline = None

        specs = build_candidate_specs()
        for algo_name, spec in specs.items():
            pipe = Pipeline(
                steps=[
                    ("preprocessor", spec["preprocessor"]),
                    ("model", spec["estimator"]),
                ]
            )
            grid = GridSearchCV(
                estimator=pipe,
                param_grid=spec["param_grid"],
                cv=tscv,
                scoring="neg_root_mean_squared_error",
                n_jobs=-1,
                refit=True,
            )
            grid.fit(X_train, y_train)
            fitted_pipe = grid.best_estimator_

            train_pred = fitted_pipe.predict(X_train)
            val_pred = fitted_pipe.predict(X_val)

            # Physical non-negativity constraint for rainfall
            if target == "rainfall_mm":
                train_pred = np.clip(train_pred, 0.0, None)
                val_pred = np.clip(val_pred, 0.0, None)

            train_m = compute_metrics(y_train, train_pred)
            val_m = compute_metrics(y_val, val_pred)

            print(
                f"  {algo_name:21s} | CV RMSE={-grid.best_score_:.3f} | "
                f"Train RMSE={train_m['rmse']:.3f} | Val RMSE={val_m['rmse']:.3f}, "
                f"MAE={val_m['mae']:.3f}, R2={val_m['r2']:.3f}"
            )

            target_results["candidates"][algo_name] = {
                "best_params": {k.replace("model__", ""): v for k, v in grid.best_params_.items()},
                "cv_rmse": float(-grid.best_score_),
                "train": train_m,
                "val": val_m,
            }
            all_val_metrics_for_plot[target][algo_name] = val_m

            if val_m["rmse"] < best_val_rmse:
                best_val_rmse = val_m["rmse"]
                best_algo_name = algo_name
                best_pipeline = fitted_pipe

        assert best_algo_name is not None and best_pipeline is not None
        selected_models[target] = best_algo_name

        # Evaluate ONLY the validation-selected best model on the untouched Test set
        test_pred = best_pipeline.predict(X_test)
        if target == "rainfall_mm":
            test_pred = np.clip(test_pred, 0.0, None)
        test_m = compute_metrics(y_test, test_pred)
        test_predictions[target] = test_pred

        print(
            f"  --> SELECTED: {best_algo_name} | UNTOUCHED TEST: "
            f"MAE={test_m['mae']:.3f}, RMSE={test_m['rmse']:.3f}, R2={test_m['r2']:.3f}"
        )

        target_results["selected_model"] = best_algo_name
        target_results["selected_test_metrics"] = test_m
        target_results["clip_non_negative"] = (target == "rainfall_mm")
        all_metrics["targets"][target] = target_results

        # Serialize preprocessor and model separately (fitted strictly on X_train)
        short = TARGET_SHORT_NAMES[target]
        fitted_preprocessor = best_pipeline.named_steps["preprocessor"]
        fitted_model = best_pipeline.named_steps["model"]

        with open(ARTIFACTS_DIR / f"{short}_preprocessor.pkl", "wb") as f:
            pickle.dump(fitted_preprocessor, f)
        with open(ARTIFACTS_DIR / f"{short}_model.pkl", "wb") as f:
            pickle.dump(fitted_model, f)

    # Save feature schema
    feature_schema = {
        "feature_columns": FEATURE_COLUMNS,
        "feature_count": len(FEATURE_COLUMNS),
        "required_history_months": REQUIRED_HISTORY_MONTHS,
        "required_history_columns": ["rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"],
        "forecast_horizon": "1-month-ahead (using observations up to month t to predict month t+1)",
        "targets": {t: {"short_name": TARGET_SHORT_NAMES[t], "units": TARGET_UNITS[t]} for t in TARGET_COLUMNS},
    }
    with open(ARTIFACTS_DIR / "feature_schema.json", "w", encoding="utf-8") as f:
        json.dump(feature_schema, f, indent=2)

    # Save model metadata
    metadata = {
        "module": "weather",
        "project": "ArgiCast AI",
        "region": "Karnataka, India",
        "frequency": "monthly",
        "forecast_horizon_months": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "training_date_range": all_metrics["split_info"]["train_range"],
        "validation_date_range": all_metrics["split_info"]["val_range"],
        "test_date_range": all_metrics["split_info"]["test_range"],
        "required_history_months": REQUIRED_HISTORY_MONTHS,
        "selected_models": {
            target: {
                "algorithm": selected_models[target],
                "model_file": f"{TARGET_SHORT_NAMES[target]}_model.pkl",
                "preprocessor_file": f"{TARGET_SHORT_NAMES[target]}_preprocessor.pkl",
                "units": TARGET_UNITS[target],
                "clip_non_negative": (target == "rainfall_mm"),
                "validation_metrics": all_metrics["targets"][target]["candidates"][selected_models[target]]["val"],
                "test_metrics": all_metrics["targets"][target]["selected_test_metrics"],
            }
            for target in TARGET_COLUMNS
        },
    }
    with open(ARTIFACTS_DIR / "weather_model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    with open(ARTIFACTS_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(all_metrics, f, indent=2)

    # Generate evaluation & residual plots
    generate_evaluation_plots(test_df, test_predictions, selected_models, all_val_metrics_for_plot)

    print(f"\nAll artifacts saved to: {ARTIFACTS_DIR}")
    print(f"All plots saved to:     {EVAL_DIR}")
    return all_metrics


if __name__ == "__main__":
    run_training_pipeline()
