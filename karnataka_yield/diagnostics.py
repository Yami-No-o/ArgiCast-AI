"""Render scientific figures from an existing benchmark export."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

from .catalog import DISTRICT_ALIAS
from .modeling import TARGET


def save(figure, path):
    figure.savefig(path, dpi=165, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def error_figures(frame, out):
    figure, (scatter, residual) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    for season, rows in frame.groupby("season", observed=True):
        scatter.scatter(rows[TARGET], rows.predicted_kg_ha, s=18, alpha=0.5, label=season)
    limit = float(frame[[TARGET, "predicted_kg_ha"]].max().max())
    scatter.plot([0, limit], [0, limit], linestyle="--", color="gray", linewidth=1)
    scatter.set(title="Observed and estimated yields", xlabel="Recorded yield (kg/ha)",
                ylabel="Estimated yield (kg/ha)")
    scatter.legend()
    residual.hist(frame.error_kg_ha, bins=30, color="#187365")
    residual.axvline(0, color="black", linewidth=1)
    residual.set(title="Signed prediction errors", xlabel="Prediction minus recorded yield (kg/ha)",
                 ylabel="District observations")
    save(figure, out / "observed_and_residuals.png")


def group_errors(frame, out):
    absolute = frame.assign(absolute=frame.error_kg_ha.abs())
    figure, (crop, annual) = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    summary = absolute.groupby(["season", "crop"], observed=True).absolute.mean().sort_values()
    crop.barh([" / ".join(pair) for pair in summary.index], summary, color="#187365")
    crop.set(xlabel="MAE (kg/ha)", title="Yield error by crop and season")
    temporal = absolute.groupby(["year", "season"], observed=True).absolute.mean().unstack()
    temporal.plot(kind="bar", ax=annual, color=["#187365", "#d38031", "#36548c"])
    annual.set(xlabel="Crop start year", ylabel="MAE (kg/ha)", title="Yield error by year and season")
    annual.tick_params(axis="x", rotation=0)
    save(figure, out / "crop_season_year_mae.png")

    district = absolute.groupby("district", observed=True).absolute.mean().sort_values()
    figure, ax = plt.subplots(figsize=(8, max(4, len(district) * 0.25)), layout="constrained")
    ax.barh(district.index, district, color="#187365")
    ax.set(xlabel="MAE (kg/ha)", title="District yield error")
    save(figure, out / "district_mae.png")


def trial_figures(log, importance, info, out):
    trials = log.loc[log.experiment.eq("algorithm")]
    figure, (curve, scores) = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
    candidate = trials.loc[trials.method.eq(info["algorithm"])].sort_values("train_rows")
    for key, fold in candidate.groupby("protocol", observed=True):
        curve.plot(fold.train_rows, fold.mae_kg_ha, "o-", label=f"{key} validation")
        curve.plot(fold.train_rows, fold.train_mae_kg_ha, "x--", label=f"{key} training")
    curve.set(title="Training and validation by fitting sample size",
              xlabel="Training district-years", ylabel="MAE (kg/ha)")
    curve.legend(fontsize="small")
    ranking = trials.groupby("method", observed=True).macro_crop_season_wape_percent.mean().sort_values()
    scores.barh(ranking.index, ranking, color="#36548c")
    scores.set(title="Validation trial scores", xlabel="Macro crop-season WAPE (%)")
    save(figure, out / "training_validation_and_trials.png")
    if not importance.empty:
        ranks = importance.sort_values("macro_wape_increase_pp").tail(15)
        figure, ax = plt.subplots(figsize=(9, 5), layout="constrained")
        ax.barh(ranks.feature, ranks.macro_wape_increase_pp, color="#187365")
        ax.axvline(0, color="gray", linewidth=1)
        ax.set(title="Calibration-set permutation importance",
               xlabel="Change in macro WAPE (percentage points)")
        save(figure, out / "feature_importance.png")


def district_map(boundaries, frame, out):
    errors = frame.assign(absolute=frame.error_kg_ha.abs()).groupby("district").absolute.mean()
    evaluated, values, missing = [], [], []
    with ZipFile(boundaries) as archive, archive.open("district_nwic.GeoJSON") as raw:
        for line in raw:
            if b'"state_name": "Karnataka"' not in line:
                continue
            feature = json.loads(line.strip().rstrip(b","))
            district = feature["properties"]["district"].casefold()
            district = DISTRICT_ALIAS.get(district, district)
            geometry = feature["geometry"]
            polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
            for polygon in polygons:
                exterior = np.asarray(polygon[0])[:, :2]
                if district in errors:
                    evaluated.append(exterior)
                    values.append(errors[district])
                else:
                    missing.append(exterior)
    if not evaluated:
        return
    figure, ax = plt.subplots(figsize=(7, 7), layout="constrained")
    ax.add_collection(PolyCollection(missing, facecolors="#eaeaea", edgecolors="white", linewidths=0.6))
    layer = PolyCollection(evaluated, array=np.asarray(values), cmap="viridis",
                           edgecolors="white", linewidths=0.6)
    ax.add_collection(layer)
    ax.autoscale()
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title("Mean absolute yield error in evaluated districts")
    figure.colorbar(layer, ax=ax, label="MAE (kg/ha)", shrink=0.68)
    ax.text(0, -0.03, "Grey districts have no matched test metric.", transform=ax.transAxes, fontsize=9)
    save(figure, out / "district_error_map.png")


def render(benchmark, boundaries=None):
    for metadata in Path(benchmark).glob("*/metadata.json"):
        stage = metadata.parent
        info = json.loads(metadata.read_text(encoding="utf-8"))
        frame = pd.read_csv(stage / "predictions.csv")
        selected = frame.loc[frame.partition.eq("test") & frame.method.eq(info["architecture"])]
        if selected.empty:
            continue
        output = stage / "figures"
        output.mkdir(exist_ok=True)
        error_figures(selected, output)
        group_errors(selected, output)
        trial_figures(pd.read_csv(stage / "experiment_log.csv"),
                      pd.read_csv(stage / "calibration_permutation_importance.csv"), info, output)
        if boundaries:
            district_map(boundaries, selected, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    parser.add_argument("--boundaries", type=Path)
    args = parser.parse_args()
    render(args.benchmark, args.boundaries)
