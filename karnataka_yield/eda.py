"""Summarize Karnataka APY coverage and development-only yield distributions."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .catalog import DISTRICTS
from .modeling import HISTORY, KEYS, STAGES, TARGET

FEATURE_LABELS = {
    "lag2_yield_kg_ha": "Two-year yield lag",
    "rolling3_yield_kg_ha": "Three-year yield mean",
    "rolling5_yield_kg_ha": "Five-year yield mean",
    "weather_rain_mm": "Total rainfall",
    "weather_rain_mm_anomaly": "Rainfall anomaly",
    "weather_longest_dry_days": "Longest dry spell",
    "weather_longest_wet_days": "Longest wet spell",
    "weather_wet_days": "Rainy days",
    "weather_tmin_c": "Mean daily minimum temperature",
    "weather_tmax_c": "Mean daily maximum temperature",
    "weather_peak_tmax_c": "Peak daily maximum temperature",
    "weather_tmax_c_anomaly": "Maximum temperature anomaly",
}


def feature_columns(frame):
    return [name for name in frame.columns if name in HISTORY or name.startswith(("weather_", "soil_"))
            if pd.api.types.is_numeric_dtype(frame[name])]


def coverage(frame, keys, suffix):
    return frame.groupby(keys, observed=True).agg(**{
        f"{suffix}_rows": ("year", "size"),
        f"{suffix}_years": ("year", "nunique"),
        f"{suffix}_districts": ("district", "nunique"),
        f"{suffix}_first_year": ("year", "min"),
        f"{suffix}_last_year": ("year", "max"),
    })


def coverage_tables(master, distinct, out):
    metric = master.loc[master.metric_target_available & ~master.duplicate_key]
    for columns, name in [
        (["crop", "season"], "crop_season"),
        (["district"], "district"),
        (["year", "season"], "year_season"),
    ]:
        table = coverage(master, columns, "master").join(
            coverage(metric, columns, "metric")
        ).join(coverage(distinct, columns, "pilot"))
        if name == "district":
            table = table.reindex(DISTRICTS)
        counts = table.filter(regex=r"_(rows|years|districts)$").columns
        table[counts] = table[counts].fillna(0).astype(int)
        table.to_csv(out / f"coverage_by_{name}.csv")


def missingness(panel, features):
    blocks = []
    for stage, group in panel.groupby("stage", observed=True):
        for name in features:
            missing = int(group[name].isna().sum())
            blocks.append({
                "stage": stage, "feature": name, "rows": len(group), "missing_rows": missing,
                "missing_percent": 100 * missing / len(group),
                "expected_missing": stage == "pre_sowing" and name.startswith("weather_"),
            })
    return pd.DataFrame(blocks)


def descriptive_and_outliers(development, out):
    by_crop = development.groupby(["crop", "season"], observed=True)[TARGET]
    desc = by_crop.agg(rows="size", mean="mean", std="std", min="min", median="median", max="max")
    quantiles = by_crop.quantile([0.05, 0.25, 0.75, 0.95]).unstack()
    quantiles.columns = ["p05", "q25", "q75", "p95"]
    zeros = by_crop.apply(lambda values: int(values.eq(0).sum())).rename("recorded_zeros")
    desc = desc.join(quantiles).join(zeros)
    desc.to_csv(out / "development_yield_statistics_kg_ha.csv")
    spread = desc.q75 - desc.q25
    fences = desc.assign(low=desc.q25 - 3 * spread, high=desc.q75 + 3 * spread)
    review = development[[*KEYS, TARGET, "estimate_status"]].join(fences[["low", "high"]], on=["crop", "season"])
    review["iqr_flag"] = review[TARGET].lt(review.low) | review[TARGET].gt(review.high)
    review["recorded_zero"] = review[TARGET].eq(0)
    review = review.loc[review.iqr_flag | review.recorded_zero]
    review.to_csv(out / "development_outlier_review.csv", index=False)
    return desc, review


def associations(development, features, out):
    target_rows, predictor_rows = [], []
    for (stage, crop, season), group in development.groupby(["stage", "crop", "season"], observed=True):
        keys = {"stage": stage, "crop": crop, "season": season}
        usable = [feature for feature in features if group[feature].nunique() > 1]
        correlations = group[usable].corr(method="spearman", min_periods=20)
        for index, first in enumerate(usable):
            for second in usable[index + 1:]:
                association = correlations.loc[first, second]
                if pd.notna(association) and abs(association) >= 0.9:
                    predictor_rows.append({
                        **keys, "feature_a": first, "feature_b": second, "spearman_rho": association,
                        "n": int(group[[first, second]].dropna().shape[0]),
                    })
        for feature in usable:
            matched = group[["district", feature, TARGET]].dropna()
            if len(matched) < 20 or matched[TARGET].nunique() <= 1:
                continue
            centered = matched[[feature, TARGET]] - matched.groupby("district")[[feature, TARGET]].transform("mean")
            target_rows.append({
                **keys, "feature": feature, "matched_rows": len(matched),
                "matched_districts": int(matched.district.nunique()),
                "spearman_rho": matched[feature].corr(matched[TARGET], method="spearman"),
                "within_district_pearson_r": centered[feature].corr(centered[TARGET]),
            })
    target = pd.DataFrame(target_rows)
    target.to_csv(out / "development_feature_associations.csv", index=False)
    pd.DataFrame(predictor_rows, columns=[
        "stage", "crop", "season", "feature_a", "feature_b", "spearman_rho", "n",
    ]).to_csv(out / "development_collinearity_review.csv", index=False)
    return target


def save(figure, path):
    figure.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def plot_coverage(master, distinct, out):
    figure, axes = plt.subplots(2, 1, sharex=True, figsize=(10, 6), layout="constrained")
    for ax, data, title in zip(axes, (master, distinct), ("Master APY labels", "Pilot outcome records")):
        series = data.groupby(["year", "season"], observed=True).size().unstack(fill_value=0)
        for season, color in [("Kharif", "#187365"), ("Rabi", "#36548c"), ("Summer", "#d38031"),
                              ("Whole Year", "#7f567e")]:
            if season in series:
                ax.plot(series.index, series[season], label=season, color=color, marker=".", markersize=5)
        ax.set(title=title, ylabel="District-crop records")
        ax.legend(ncols=4, fontsize=9)
    axes[-1].set_xlabel("Crop start year")
    save(figure, out / "year_and_season_coverage.png")


def plot_distributions(development, fit_through, out):
    groups = list(development.groupby(["season", "crop"], observed=True)[TARGET])
    figure, ax = plt.subplots(figsize=(9, max(5, len(groups) * .32)), layout="constrained")
    ax.boxplot([values for _, values in groups], whis=3,
               vert=False, flierprops={"marker": ".", "markersize": 3, "alpha": 0.6},
               medianprops={"color": "#187365", "linewidth": 1.8})
    ax.set_yticks(np.arange(1, len(groups) + 1), [" / ".join(pair) for pair, _ in groups])
    ax.set(title=f"Yield distributions in development years through {fit_through}", xlabel="Recorded yield (kg/ha)")
    save(figure, out / "development_crop_yield_distributions.png")


def plot_heatmap(matrix, out, title, minimum, maximum, palette, units, mark_missing=False):
    figure, ax = plt.subplots(figsize=(10, max(4, len(matrix) * .36)), layout="constrained")
    colormap = plt.get_cmap(palette).copy()
    colormap.set_bad("#eeeeee")
    heat = ax.imshow(matrix.to_numpy().astype(float), aspect="auto", cmap=colormap, vmin=minimum, vmax=maximum)
    ax.set_xticks(np.arange(len(matrix.columns)), matrix.columns, rotation=35, ha="right")
    ax.set_yticks(np.arange(len(matrix.index)), matrix.index)
    if mark_missing and matrix.isna().any().any():
        title += "\nGrey cells indicate insufficient paired observations"
    ax.set_title(title)
    figure.colorbar(heat, ax=ax, label=units)
    save(figure, out)


def write_summary(master, distinct, panel, development, review, fit_through, master_path, panel_path, out):
    summary = {
        "master_rows": len(master), "master_first_year": int(master.year.min()),
        "master_last_year": int(master.year.max()), "master_districts": int(master.district.nunique()),
        "master_crop_labels": int(master.crop.nunique()),
        "master_rows_missing_metric_target": int(master[TARGET].isna().sum()),
        "master_metric_yield_zeros": int(master[TARGET].eq(0).sum()),
        "duplicate_key_rows": int(master.duplicate_key.sum()),
        "outcome_status_rows": master.estimate_status.value_counts(dropna=False).to_dict(),
        "pilot_unique_district_crop_season_year_rows": len(distinct), "pilot_stage_rows": len(panel),
        "development_fit_through": fit_through, "development_outcome_rows": len(development),
        "development_yield_zeros": int(development[TARGET].eq(0).sum()),
        "development_iqr_review_flags": int(review.iqr_flag.sum()),
        "master_sha256": hashlib.sha256(master_path.read_bytes()).hexdigest(),
        "panel_sha256": hashlib.sha256(panel_path.read_bytes()).hexdigest(),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run(master_path, panel_path, out, fit_through=2013):
    master_path, panel_path, out = Path(master_path), Path(panel_path), Path(out)
    master, panel = (pd.read_csv(path) for path in [master_path, panel_path])
    out.mkdir(parents=True, exist_ok=True)
    distinct = panel.drop_duplicates(KEYS)
    development = panel.loc[panel.year.le(fit_through)]
    fit_distinct = distinct.loc[distinct.year.le(fit_through)]
    if fit_distinct.empty:
        raise ValueError("No observations precede the requested development cutoff.")
    coverage_tables(master, distinct, out)
    _, review = descriptive_and_outliers(fit_distinct, out)
    features = feature_columns(panel)
    missing = missingness(panel, features)
    missing.to_csv(out / "stage_feature_missingness.csv", index=False)
    association = associations(development, features, out)
    plot_coverage(master, distinct, out)
    plot_distributions(fit_distinct, fit_through, out)
    missing_plot = missing.pivot(index="feature", columns="stage", values="missing_percent").reindex(columns=STAGES)
    missing_plot = missing_plot.rename(index=FEATURE_LABELS, columns=lambda name: name.replace("_", "-").capitalize())
    plot_heatmap(missing_plot, out / "stage_feature_missingness.png",
                 "Missing inputs by prediction stage\nPre-sowing weather is intentionally blank",
                 0, 100, "YlGnBu", "Missing (%)")
    last = association.loc[association.stage.eq("pre_harvest")]
    if not last.empty:
        matrix = last.pivot(index=["season", "crop"], columns="feature", values="within_district_pearson_r")
        matrix.index = [" / ".join(pair) for pair in matrix.index]
        matrix = matrix.rename(columns=FEATURE_LABELS)
        plot_heatmap(matrix, out / "development_feature_associations.png",
                     f"Pre-harvest feature and yield associations through {fit_through}",
                     -1, 1, "BrBG", "Within-district Pearson r", mark_missing=True)
    return write_summary(master, distinct, panel, fit_distinct, review, fit_through, master_path, panel_path, out)


if __name__ == "__main__":
    processed = Path(__file__).resolve().parent / "data" / "processed"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master", type=Path, default=processed / "master_yield.csv")
    parser.add_argument("--panel", type=Path, default=processed / "model_panel.csv")
    parser.add_argument("--output", type=Path, default=processed / "eda")
    parser.add_argument("--fit-through", type=int, default=2013)
    args = parser.parse_args()
    print(json.dumps(run(args.master, args.panel, args.output, args.fit_through), indent=2))
