"""Train and evaluate stage-specific district yield models on hosted Colab."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.model_selection import ParameterSampler
from sklearn.pipeline import make_pipeline as sklearn_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits


SEED = 42
TARGET = "yield_kg_ha"
KEYS = ["district", "crop", "season", "year"]
CATEGORICAL = ["district", "crop", "season", "category"]
HISTORY = ["lag2_yield_kg_ha", "rolling3_yield_kg_ha", "rolling5_yield_kg_ha"]
STAGES = ["pre_sowing", "early", "mid", "pre_harvest"]
ARCHITECTURES = ["unified", "individual", "category", "hybrid", "ensemble"]
MIN_ROWS = 60
MIN_YEARS = 8
LABEL_LAG = 2
INTERVAL_LEVEL = 0.8


def candidates(quick):
    """Prespecified search space. log1p retains legitimate zero yields."""
    options = {
        "ridge": Ridge(alpha=10, solver="lsqr"),
        "hist_gb": HistGradientBoostingRegressor(
            learning_rate=0.07, max_iter=105, max_leaf_nodes=15, min_samples_leaf=25,
            l2_regularization=2, early_stopping=False, random_state=SEED
        ),
        "extra_trees": ExtraTreesRegressor(
            n_estimators=40 if quick else 120, max_depth=12,
            min_samples_leaf=5, max_features=0.75, random_state=SEED, n_jobs=2
        ),
    }
    if not quick:
        options.update({
            "linear": LinearRegression(),
            "ridge_stronger": Ridge(alpha=100, solver="lsqr"),
            "lasso": Lasso(alpha=0.005, random_state=SEED),
            "elastic_net": ElasticNet(alpha=0.005, l1_ratio=0.5, random_state=SEED),
            "hist_gb_shallow": HistGradientBoostingRegressor(
                learning_rate=0.05, max_iter=160, max_leaf_nodes=7, min_samples_leaf=35,
                l2_regularization=5, early_stopping=False, random_state=SEED
            ),
            "random_forest": RandomForestRegressor(
                n_estimators=100, max_depth=10, min_samples_leaf=5, max_features=0.75,
                random_state=SEED, n_jobs=2
            ),
        })
        space = {
            "learning_rate": [0.035, 0.05, 0.08, 0.12],
            "max_iter": [75, 125, 200],
            "max_leaf_nodes": [7, 15, 31],
            "min_samples_leaf": [15, 30, 55],
            "l2_regularization": [0.5, 2, 8],
        }
        for number, params in enumerate(ParameterSampler(space, n_iter=8, random_state=SEED), 1):
            options[f"hist_gb_trial_{number}"] = HistGradientBoostingRegressor(
                **params, early_stopping=False, random_state=SEED
            )
    return options


def numeric_features(frame):
    return [
        column for column in frame.columns
        if (column == "year" or column in HISTORY or column.startswith(("weather_", "soil_")))
        and pd.api.types.is_numeric_dtype(frame[column])
        and frame[column].notna().any()
    ]


def make_pipeline(estimator, numeric):
    preprocess = ColumnTransformer([
        ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ("number", sklearn_pipeline(
            SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
            StandardScaler(),
        ), numeric),
    ])
    return sklearn_pipeline(
        preprocess,
        TransformedTargetRegressor(
            regressor=sklearn.base.clone(estimator), func=np.log1p, inverse_func=np.expm1
        ),
    )


def fit_pipeline(estimator, numeric, train):
    model = make_pipeline(estimator, numeric)
    return model.fit(train, train[TARGET])


def infer(pipeline, frame):
    return np.maximum(pipeline.predict(frame), 0.0)


def fit_architectures(train, numeric, estimator, architectures, unified=None):
    """Share fitted estimators across controlled architecture comparisons."""
    unified = unified if unified is not None else fit_pipeline(estimator, numeric, train)
    groups = {}
    for group, architectures_needed in [
        ("crop", {"individual", "ensemble"}),
        ("category", {"category", "ensemble"}),
    ]:
        if architectures_needed.intersection(architectures):
            groups[group] = {
                str(label): fit_pipeline(estimator, numeric, group_rows)
                for label, group_rows in train.groupby(group, observed=True)
            }
    # Crop-season adjustments shrink the mean residual on the log scale toward zero.
    offsets = {}
    if "hybrid" in architectures:
        residuals = np.log1p(train[TARGET]) - np.log1p(infer(unified, train))
        grouped = train.assign(residual=residuals).groupby(["crop", "season"], observed=True)
        offsets = {
            key: float(row["sum"] / (row["size"] + 60))
            for key, row in grouped.residual.agg(["size", "sum"]).iterrows()
        }
    return {"unified": unified, "groups": groups, "offsets": offsets}


def architecture_prediction(models, architecture, frame):
    base = infer(models["unified"], frame)
    if architecture == "unified":
        return base
    if architecture == "hybrid":
        offset = [
            models["offsets"].get(key, 0.0) for key in zip(frame.crop, frame.season)
        ]
        return np.maximum(np.expm1(np.log1p(base) + offset), 0.0)

    def group_prediction(key):
        predicted = base.copy()
        for label, indices in frame.groupby(key, observed=True).indices.items():
            model = models["groups"][key].get(str(label))
            if model is not None:
                predicted[indices] = infer(model, frame.iloc[indices])
        return predicted

    if architecture == "individual":
        return group_prediction("crop")
    if architecture == "category":
        return group_prediction("category")
    return (base + group_prediction("crop") + group_prediction("category")) / 3


def supported_pairs(train):
    stats = train.groupby(["crop", "season"], observed=True).agg(
        training_rows=(TARGET, "size"), training_years=("year", "nunique"),
        training_districts=("district", "nunique"),
    )
    return stats.assign(supported=(
        stats.training_rows.ge(MIN_ROWS) & stats.training_years.ge(MIN_YEARS)
        & stats.training_districts.ge(5)
    ))


def in_pairs(frame, pairs):
    return frame.loc[pd.MultiIndex.from_frame(frame[["crop", "season"]]).isin(pairs)]


def temporal_splits(frame, test_years, quick):
    years = sorted(frame.year.unique())
    test = list(test_years) if test_years else years[-2:]
    if not test or not all(year in years for year in test):
        raise ValueError("All test years must appear in the stage data.")
    available = [year for year in years if year <= min(test) - LABEL_LAG]
    calibration_years = available[-2:]
    if len(calibration_years) < 2:
        raise ValueError("Two calibration years and a separate test period are required.")
    development = [year for year in years if year <= min(calibration_years) - LABEL_LAG]
    validation_years = [
        year for year in development
        if sum(other <= year - LABEL_LAG for other in years) >= MIN_YEARS
    ][-(2 if quick else 4):]
    if len(validation_years) < 2:
        raise ValueError("Insufficient chronological history for two validation folds.")
    folds = []
    for year in validation_years:
        available_train = frame.loc[frame.year.le(year - LABEL_LAG)]
        validation = frame.loc[frame.year.eq(year)]
        folds.append(("expanding", int(year), available_train, validation))
        rolling = available_train.loc[available_train.year.ge(year - LABEL_LAG - 9)]
        if len(rolling) < len(available_train):
            folds.append(("rolling10", int(year), rolling, validation))
    training = frame.loc[frame.year.le(min(calibration_years) - LABEL_LAG)]
    calibration = frame.loc[frame.year.isin(calibration_years)]
    testing = frame.loc[frame.year.isin(test)]
    return folds, training, calibration, testing


def metrics(observed, predicted):
    observed = np.asarray(observed, dtype=float)
    error = np.asarray(predicted, dtype=float) - observed
    absolute = np.abs(error)
    mean = float(observed.mean())
    denominator = ((observed - mean) ** 2).sum()
    nonzero = observed > 0
    rmse = float(np.sqrt(np.mean(error**2)))
    return {
        "n": int(len(observed)),
        "r2": float(1 - (error**2).sum() / denominator) if denominator else None,
        "mae_kg_ha": float(absolute.mean()), "rmse_kg_ha": rmse,
        "nrmse_percent_of_mean": 100 * rmse / mean if mean > 0 else None,
        "mape_nonzero_percent": 100 * float(np.mean(absolute[nonzero] / observed[nonzero])) if nonzero.any() else None,
        "mape_n": int(nonzero.sum()),
        "wape_percent": 100 * float(absolute.mean()) / mean if mean > 0 else None,
        "median_ae_kg_ha": float(np.median(absolute)),
        "bias_kg_ha": float(error.mean()),
    }


def macro_wape(frame, predicted):
    data = frame[["crop", "season", TARGET]].assign(error=np.abs(frame[TARGET].to_numpy()-predicted))
    totals = data.groupby(["crop", "season"], observed=True)[[TARGET, "error"]].sum()
    valid = totals[TARGET] > 0
    return 100 * float((totals.loc[valid, "error"] / totals.loc[valid, TARGET]).mean())


def summary(frame, prediction):
    return {**metrics(frame[TARGET], prediction), "macro_crop_season_wape_percent": macro_wape(frame, prediction)}


def baselines(training, frame):
    history = training.groupby(["crop", "season"], observed=True)[TARGET].median()
    district = training.groupby(["district", "crop", "season"], observed=True)[TARGET].median()
    crop_season = pd.MultiIndex.from_frame(frame[["crop", "season"]])
    location = pd.MultiIndex.from_frame(frame[["district", "crop", "season"]])
    backup = history.reindex(crop_season).fillna(training[TARGET].median()).to_numpy()
    district_median = district.reindex(location).to_numpy()
    historical = np.where(np.isfinite(district_median), district_median, backup)
    result = {"district_historical_median": historical}
    if HISTORY[0] in frame:
        lag = frame[HISTORY[0]].to_numpy()
        result["two_year_persistence"] = np.where(np.isfinite(lag), lag, historical)
    if HISTORY[2] in frame:
        rolling = frame[HISTORY[2]].to_numpy()
        result["five_year_rolling_mean"] = np.where(np.isfinite(rolling), rolling, historical)
    return result


def predictions(frame, predicted, method, partition):
    return frame[[*KEYS, "category", TARGET]].assign(
        method=method, partition=partition, predicted_kg_ha=predicted,
        error_kg_ha=predicted - frame[TARGET].to_numpy(),
    )


def grouped_report(predicted):
    reports = []
    for keys in [[], ["year"], ["crop"], ["season"], ["district"], ["crop", "season"],
                 ["rainfall_segment"]]:
        if any(key not in predicted.columns for key in keys):
            continue
        columns = ["partition", "method", *keys]
        for labels, sample in predicted.groupby(columns, observed=True):
            if len(sample) < 5:
                continue
            result = metrics(sample[TARGET], sample.predicted_kg_ha)
            coverage = sample.dropna(subset=["low_kg_ha", "high_kg_ha"])
            if not coverage.empty:
                covered = coverage[TARGET].between(coverage.low_kg_ha, coverage.high_kg_ha)
                result.update(interval_n=len(coverage), interval_coverage=float(covered.mean()),
                              mean_interval_width_kg_ha=float((coverage.high_kg_ha-coverage.low_kg_ha).mean()))
            reports.append({**dict(zip(columns, labels)), **result})
    return pd.DataFrame(reports)


def quantile(scores):
    values = np.sort(scores)
    index = math.ceil((len(values) + 1) * INTERVAL_LEVEL) - 1
    return float(values[min(index, len(values) - 1)])


def build_intervals(training, calibration, predicted):
    medians = training.groupby(["crop", "season"], observed=True)[TARGET].median().clip(lower=1)
    data = calibration[["crop", "season", "year"]].copy()
    scale = medians.reindex(pd.MultiIndex.from_frame(data[["crop", "season"]])).to_numpy()
    data["score"] = np.abs(calibration[TARGET].to_numpy() - predicted) / scale
    pooled = quantile(data.score)
    grouped = {}
    for key, group in data.groupby(["crop", "season"], observed=True):
        if len(group) >= 30 and group.year.nunique() >= 2:
            grouped[key] = quantile(group.score)
    return {"scales": medians.to_dict(), "grouped": grouped, "pooled": pooled}


def interval_width(calibration, frame):
    return np.array([
        calibration["scales"][key] * calibration["grouped"].get(key, calibration["pooled"])
        for key in zip(frame.crop, frame.season)
    ])


def add_intervals(frame, calibration, predicted):
    width = interval_width(calibration, frame)
    return np.maximum(0, predicted - width), predicted + width


def blocked_importance(models, architecture, numeric, frame):
    """Shuffle individual inputs across districts within the same calibration year."""
    rng = np.random.default_rng(SEED)
    reference = macro_wape(frame, architecture_prediction(models, architecture, frame))
    groups = list(frame.groupby(["year", "crop", "season"], observed=True).indices.values())
    rows = []
    for feature in [column for column in numeric if column != "year"]:
        shuffled = frame.copy()
        values = frame[feature].to_numpy(copy=True)
        for indices in groups:
            values[indices] = rng.permutation(values[indices])
        shuffled[feature] = values
        score = macro_wape(frame, architecture_prediction(models, architecture, shuffled))
        rows.append({"feature": feature, "macro_wape_increase_pp": score - reference})
    return pd.DataFrame(rows, columns=["feature", "macro_wape_increase_pp"])


def compare_candidates(folds, numeric, options):
    trials = []
    for protocol, year, train, validation in folds:
        for name, prediction in baselines(train, validation).items():
            trials.append({
                "experiment": "baseline", "method": name, "protocol": protocol, "year": year,
                "train_rows": len(train), **summary(validation, prediction),
            })
        for name, estimator in options.items():
            start = perf_counter()
            model = fit_pipeline(estimator, numeric, train)
            fit_seconds = perf_counter() - start
            start = perf_counter()
            prediction = infer(model, validation)
            trials.append({
                "experiment": "algorithm", "method": name, "protocol": protocol, "year": year,
                "train_rows": len(train), "fit_seconds": fit_seconds,
                "inference_seconds": perf_counter() - start,
                "train_mae_kg_ha": metrics(train[TARGET], infer(model, train))["mae_kg_ha"],
                "parameters": json.dumps(estimator.get_params(), default=str, sort_keys=True),
                **summary(validation, prediction),
            })

    trials = pd.DataFrame(trials)
    winner = trials.loc[trials.experiment.eq("algorithm")].groupby("method")[
        "macro_crop_season_wape_percent"
    ].mean().idxmin()
    return winner, trials


def compare_feature_sets(folds, numeric, estimator, trials, algorithm):
    no_weather = [name for name in numeric if not name.startswith("weather_")]
    if no_weather == numeric:
        return numeric, "all", pd.DataFrame()
    alternative = []
    for protocol, year, train, validation in folds:
        started = perf_counter()
        model = fit_pipeline(estimator, no_weather, train)
        alternative.append({
            "experiment": "ablation", "method": "without_weather", "protocol": protocol,
            "year": year, "train_rows": len(train), "fit_seconds": perf_counter() - started,
            **summary(validation, infer(model, validation)),
        })
    alternative = pd.DataFrame(alternative)
    original = trials.loc[(trials.experiment == "algorithm") & trials.method.eq(algorithm)].copy()
    original = original.assign(experiment="ablation", method="all")
    feature_trials = pd.concat([original, alternative], ignore_index=True)
    scores = feature_trials.groupby("method").macro_crop_season_wape_percent.mean()
    if scores["without_weather"] <= scores["all"]:
        return no_weather, "without_weather", feature_trials
    return numeric, "all", feature_trials


def compare_architectures(folds, numeric, estimator):
    trials = []
    crop_metrics = []
    for protocol, year, train, validation in folds:
        started = perf_counter()
        models = fit_architectures(train, numeric, estimator, ARCHITECTURES)
        fit_seconds = perf_counter() - started
        methods = baselines(train, validation)
        for method in ARCHITECTURES:
            started = perf_counter()
            methods[method] = architecture_prediction(models, method, validation)
            trials.append({
                "experiment": "architecture", "method": method, "protocol": protocol, "year": year,
                "train_rows": len(train), "joint_architecture_fit_seconds": fit_seconds,
                "inference_seconds": perf_counter() - started,
                **summary(validation, methods[method]),
            })
        for method, predicted in methods.items():
            frame = predictions(validation, predicted, method, protocol)
            for (crop, season), group in frame.groupby(["crop", "season"], observed=True):
                crop_metrics.append({
                    "crop": crop, "season": season, "method": method, "protocol": protocol,
                    "year": year, **metrics(group[TARGET], group.predicted_kg_ha),
                })
    trials = pd.DataFrame(trials)
    winner = trials.groupby("method").macro_crop_season_wape_percent.mean().idxmin()
    return winner, trials, pd.DataFrame(crop_metrics)


def spatial_checks(training, test, estimator, numeric, architecture, quick):
    """Held-out districts have known prior-year yield inputs, with no fitted labels there."""
    labels = sorted(training.district.unique(), key=lambda name: hashlib.sha256(name.encode()).hexdigest())
    prior_districts = set(labels)
    groups = [set(labels[i::3]) for i in range(3)]
    outputs = []
    for districts in groups[:1] if quick else groups:
        fit = training.loc[~training.district.isin(districts)]
        score = test.loc[test.district.isin(districts & prior_districts)]
        if fit.empty or score.empty:
            continue
        fit_pairs = fit.groupby(["crop", "season"], observed=True).size().index
        score = in_pairs(score, fit_pairs)
        if score.empty:
            continue
        bundle = fit_architectures(fit, numeric, estimator, [architecture])
        methods = baselines(fit, score)
        methods[architecture] = architecture_prediction(bundle, architecture, score)
        outputs.extend(predictions(score, pred, name, "district_holdout") for name, pred in methods.items())
    return outputs


def pair_metadata(training, validation, winner):
    fallback_names = {"district_historical_median", "two_year_persistence", "five_year_rolling_mean"}
    scores = validation.groupby(["crop", "season", "method"], observed=True).wape_percent.mean()
    support = []
    for (crop, season), group in training.groupby(["crop", "season"], observed=True):
        pair_scores = scores.loc[(crop, season)] if (crop, season) in scores.index.droplevel("method") else pd.Series(dtype=float)
        baseline = pair_scores.loc[pair_scores.index.isin(fallback_names)].dropna()
        candidate = pair_scores.get(winner, np.nan)
        support.append({
            "crop": crop, "season": season, "category": str(group.category.iloc[0]),
            "training_rows": len(group), "training_districts": int(group.district.nunique()),
            "first_year": int(group.year.min()), "last_year": int(group.year.max()),
            "trained_districts": sorted(set(group.district)),
            "beats_baseline_on_validation": bool(candidate < baseline.min()) if len(baseline) else False,
        })
    return support


def add_rainfall_segments(training, frame, evaluation):
    """Band rainfall using training information within the same crop and season."""
    feature = "weather_rain_mm_anomaly"
    if feature not in frame:
        return evaluation
    history = training.groupby(["crop", "season"], observed=True)[feature]
    thresholds = history.quantile([0.2, 0.8]).unstack().rename(columns={0.2: "low", 0.8: "high"})
    weather = frame[[*KEYS, feature]].join(thresholds, on=["crop", "season"])
    valid = weather[[feature, "low", "high"]].notna().all(axis=1) & weather.low.lt(weather.high)
    weather["rainfall_segment"] = pd.Series(pd.NA, index=weather.index, dtype="string")
    weather.loc[valid, "rainfall_segment"] = np.select(
        [weather.loc[valid, feature] <= weather.loc[valid, "low"],
         weather.loc[valid, feature] >= weather.loc[valid, "high"]],
        ["low_rainfall", "high_rainfall"], default="middle",
    )
    return evaluation.merge(weather[[*KEYS, "rainfall_segment"]], how="left", on=KEYS, validate="many_to_one")


def run_stage(frame, out, test_years, quick):
    folds, training, calibration, test = temporal_splits(frame, test_years, quick)
    earliest = min((part[2] for part in folds), key=len)
    stats = supported_pairs(earliest)
    out.mkdir(parents=True, exist_ok=True)
    stats.to_csv(out / "crop_season_support.csv")
    supported = stats.index[stats.supported]
    if not len(supported):
        raise ValueError("No crop-season pair meets the minimum history thresholds.")
    folds = [(protocol, year, in_pairs(train, supported), in_pairs(validation, supported))
             for protocol, year, train, validation in folds]
    folds = [fold for fold in folds if not fold[2].empty and not fold[3].empty]
    training, calibration, test = [in_pairs(part, supported) for part in (training, calibration, test)]
    if not folds or any(part.empty for part in (training, calibration, test)):
        raise ValueError("The common crop-season panel has an empty evaluation partition.")
    numeric = numeric_features(pd.concat([fold[2] for fold in folds], ignore_index=True))
    options = candidates(quick)
    algorithm, tuning = compare_candidates(folds, numeric, options)
    numeric, feature_set, ablation = compare_feature_sets(folds, numeric, options[algorithm], tuning, algorithm)
    architecture, selection, crop_validation = compare_architectures(folds, numeric, options[algorithm])
    pd.concat([tuning, ablation, selection], ignore_index=True).to_csv(out / "experiment_log.csv", index=False)
    crop_validation.to_csv(out / "validation_by_crop_season.csv", index=False)

    start = perf_counter()
    models = fit_architectures(training, numeric, options[algorithm], ARCHITECTURES)
    refit_seconds = perf_counter() - start
    log = []
    for partition, part in [("train", training), ("calibration", calibration), ("test", test)]:
        methods = baselines(training, part)
        for method in ARCHITECTURES:
            methods[method] = architecture_prediction(models, method, part)
        for name, predicted in methods.items():
            log.append(predictions(part, predicted, name, partition))

    uncertainty = build_intervals(training, calibration, architecture_prediction(models, architecture, calibration))
    for prediction in log:
        if prediction.method.iloc[0] == architecture and prediction.partition.iloc[0] == "test":
            prediction["low_kg_ha"], prediction["high_kg_ha"] = add_intervals(
                prediction, uncertainty, prediction.predicted_kg_ha.to_numpy()
            )
            prediction["interval_reference"] = [
                "crop_season" if key in uncertainty["grouped"] else "pooled"
                for key in zip(prediction.crop, prediction.season)
            ]
    log.extend(spatial_checks(training, test, options[algorithm], numeric, architecture, quick))
    evaluation = pd.concat(log, ignore_index=True)
    evaluation = add_rainfall_segments(training, frame, evaluation)
    evaluation.to_csv(out / "predictions.csv", index=False)
    grouped_report(evaluation).to_csv(out / "metrics_by_segment.csv", index=False)
    comparison = []
    for (partition, name), group in evaluation.groupby(["partition", "method"], observed=True):
        comparison.append({
            "partition": partition, "method": name,
            "selected": name == architecture, **summary(group, group.predicted_kg_ha.to_numpy()),
        })
    pd.DataFrame(comparison).to_csv(out / "comparison.csv", index=False)
    blocked_importance(models, architecture, numeric, calibration).to_csv(
        out / "calibration_permutation_importance.csv", index=False
    )
    feature_bounds = {
        column: [float(training[column].min()), float(training[column].max())]
        for column in numeric if training[column].notna().any()
    }
    metadata = {
        "stage": out.name, "architecture": architecture, "algorithm": algorithm, "yield_unit": "kg/ha",
        "feature_set": feature_set,
        "selection_metric": "mean validation macro crop-season WAPE across chronological folds",
        "label_release_assumption": "Outcomes from at least two crop years earlier are treated as available.",
        "calibration_level": INTERVAL_LEVEL,
        "interval_limit": "Split-conformal empirical calibration. Districts within a year are dependent.",
        "min_training_rows": MIN_ROWS, "min_training_years": MIN_YEARS, "min_training_districts": 5,
        "features": [*CATEGORICAL, *numeric], "numeric_features": numeric, "training_bounds": feature_bounds,
        "training_reference": {
            column: float(training[column].median())
            for column in feature_bounds if column != "year"
        },
        "crop_season_support": pair_metadata(training, crop_validation, architecture),
        "training_years": sorted(int(year) for year in training.year.unique()),
        "validation_years": sorted({year for _, year, _, _ in folds}),
        "calibration_years": sorted(int(year) for year in calibration.year.unique()),
        "test_years": sorted(int(year) for year in test.year.unique()),
        "partition_rows": {"train": len(training), "calibration": len(calibration), "test": len(test)},
        "district_holdout_protocol": "Stable hash groups of districts, evaluated in the final years. Historical features in withheld districts remain available.",
        "total_final_fit_seconds": refit_seconds, "sklearn_version": sklearn.__version__,
    }
    keep_groups = {
        "individual": ["crop"], "category": ["category"], "ensemble": ["crop", "category"],
    }.get(architecture, [])
    models["groups"] = {key: models["groups"][key] for key in keep_groups}
    if architecture != "hybrid":
        models["offsets"] = {}
    joblib.dump(
        {"models": models, "architecture": architecture, "intervals": uncertainty},
        out / "model.joblib", compress=3
    )
    (out / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    selected = [stats for stats in comparison if stats["partition"] == "test" and stats["selected"]][0]
    print(out.name, algorithm, architecture, "test MAE", round(selected["mae_kg_ha"], 2), "kg/ha", flush=True)
    return {"stage": out.name, "algorithm": algorithm, "architecture": architecture, **selected}


def run(input_path, output_dir, test_years=None, stages=None, quick=False):
    """Run only in hosted Colab. Local machines may run inference with the saved artifacts."""
    try:
        from google import colab  # noqa: F401
    except ImportError as error:
        raise RuntimeError("Run training in hosted Google Colab.") from error
    if not os.environ.get("COLAB_RELEASE_TAG") and not Path("/content").is_dir():
        raise RuntimeError("Run training in hosted Google Colab.")
    frame = pd.read_csv(input_path)
    required = {*KEYS, "category", "stage", TARGET}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing input columns: {', '.join(sorted(missing))}")
    if frame.duplicated([*KEYS, "stage"]).any():
        raise ValueError("Duplicate district-crop-season-year-stage keys.")
    frame = frame.dropna(subset=list(required))
    if not pd.api.types.is_integer_dtype(frame.year):
        raise ValueError("Crop start years must be integers.")
    frame[TARGET] = pd.to_numeric(frame[TARGET], errors="coerce")
    frame = frame.loc[frame[TARGET].ge(0) & np.isfinite(frame[TARGET])].copy()
    for column in numeric_features(frame):
        frame[column] = frame[column].replace([np.inf, -np.inf], np.nan)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    with threadpool_limits(limits=2):
        for stage in stages or STAGES:
            if stage not in STAGES:
                raise ValueError(f"Unknown stage: {stage}")
            try:
                results.append(run_stage(frame.loc[frame.stage.eq(stage)], output / stage, test_years, quick))
            except ValueError as error:
                if not str(error).startswith((
                    "All test years", "Two calibration years", "Insufficient chronological",
                    "No crop-season", "The common crop-season",
                )):
                    raise
                print(stage, str(error), flush=True)
                results.append({"stage": stage, "skipped": str(error)})
    pd.DataFrame(results).to_csv(output / "stage_summary.csv", index=False)
    return results


def predict(records, model_dir, stage=None, explain=False):
    """Predict district yield and return empirical intervals from a trusted model export."""
    folder = Path(model_dir)
    if stage is not None:
        if stage not in STAGES:
            raise ValueError("Unknown prediction stage.")
        folder /= stage
    info = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    frame = pd.DataFrame(records)
    if frame.empty or set(KEYS).difference(frame.columns) or frame[KEYS].isna().any().any():
        raise ValueError("Supply district, crop, season and crop start year for every record.")
    support = {(row["crop"], row["season"]): row for row in info["crop_season_support"]}
    pairs = list(zip(frame.crop, frame.season))
    if any(pair not in support for pair in pairs):
        raise ValueError("One or more crop-season pairs are outside the model's supported coverage.")
    frame["category"] = [support[pair]["category"] for pair in pairs]
    for name in info["numeric_features"]:
        values = pd.to_numeric(frame.get(name, pd.Series(np.nan, index=frame.index)), errors="raise")
        frame[name] = values.replace([np.inf, -np.inf], np.nan)
    if not np.isfinite(frame.year).all() or (frame.year % 1 != 0).any():
        raise ValueError("Crop start years must be integers.")
    bundle = joblib.load(folder / "model.joblib")
    expected = architecture_prediction(bundle["models"], bundle["architecture"], frame)
    low, high = add_intervals(frame, bundle["intervals"], expected)
    output = []
    for index, row in frame.iterrows():
        key = pairs[index]
        missing = [name for name in info["numeric_features"] if pd.isna(row[name])]
        outside_range = [
            name for name, (minimum, maximum) in info["training_bounds"].items()
            if name != "year" and pd.notna(row[name]) and not minimum <= row[name] <= maximum
        ]
        flags = []
        if row.district not in support[key]["trained_districts"]:
            flags.append("district_not_in_training_for_crop_season")
        if row.year > max(info["test_years"]):
            flags.append("crop_year_beyond_evaluated_range")
        if not support[key]["beats_baseline_on_validation"]:
            flags.append("no_validation_advantage_over_historical_baselines")
        if outside_range:
            flags.append("inputs_outside_training_range")
        if missing:
            flags.append("numeric_inputs_imputed")
        if key not in bundle["intervals"]["grouped"]:
            flags.append("pooled_interval_calibration")
        estimates = {
            "district": row.district, "crop": row.crop, "season": row.season, "year": int(row.year),
            "predicted_kg_ha": float(expected[index]), "low_kg_ha": float(low[index]),
            "high_kg_ha": float(high[index]), "nominal_interval_level": info["calibration_level"],
            "reliability": "limited" if flags else "evaluated",
            "flags": flags, "missing_features": missing, "outside_range_features": outside_range,
        }
        if explain:
            effects = []
            for name, reference in info["training_reference"].items():
                if name in missing:
                    continue
                hypothetical = frame.iloc[[index]].assign(**{name: reference})
                changed = architecture_prediction(bundle["models"], bundle["architecture"], hypothetical)[0]
                effects.append({
                    "feature": name, "input": float(row[name]), "training_median": reference,
                    "change_if_replaced_kg_ha": float(changed - expected[index]),
                })
            effects.sort(key=lambda item: abs(item["change_if_replaced_kg_ha"]), reverse=True)
            estimates["local_sensitivity"] = effects[:3]
        output.append(estimates)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--test-year", type=int, action="append", dest="test_years")
    parser.add_argument("--stage", choices=STAGES, action="append", dest="stages")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    run(args.input, args.output, args.test_years, args.stages, args.quick)
