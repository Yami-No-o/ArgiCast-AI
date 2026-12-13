"""Build a provenance-preserving master and cutoff-safe district modelling panel."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import h5py
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import box
from shapely.ops import transform

from .catalog import CALENDARS, CATEGORY, CROP_ALIAS, DISTRICT_ALIAS, DISTRICTS, SPLIT_AFFECTED, STAGES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KEY = ["district", "crop", "season", "year"]
GROUP = KEY[:-1]
SOURCE_UNITS = {
    "Yield (Tonne/Hectare)": 1000,
    "Yield (Kg/Hectare)": 1,
    "kg/ha": 1,
}
WEATHER = {
    "rain": ("Rainfall", "rain", b"mm/day"),
    "tmin": ("minTemp", "tmin", b"C"),
    "tmax": ("maxTemp", "tmax", b"C"),
}


def read_master(legacy: Path, recent: Path | None):
    raw = pd.read_csv(legacy)
    base = raw.rename(columns={
        "yield_value": "source_yield", "yield_unit": "reported_unit",
        "area": "area_ha", "production": "production_reported",
    }).copy()
    base["district_reported"] = base.district
    base["crop_reported"] = base.crop
    base["season_reported"] = base.season
    base["estimate_status"] = "unspecified_archive"
    base["yield_kg_ha"] = base.source_yield * base.reported_unit.map(SOURCE_UNITS)
    base["production_t"] = base.production_reported.where(base.production_unit.eq("Production (Tonnes)"))
    if recent is not None:
        extra = pd.read_csv(recent)
        required = set(KEY) | {"yield_kg_ha", "estimate_status", "source"}
        if missing := required.difference(extra):
            raise ValueError(f"Recent APY file lacks columns: {sorted(missing)}")
        extra = extra.loc[extra.year.gt(base.year.max())].copy()
        for column in ["district", "crop", "season"]:
            extra[f"{column}_reported"] = extra.get(f"{column}_reported", extra[column])
        base = pd.concat([base, extra], ignore_index=True)
    base["district"] = base.district.str.strip().str.casefold().map(DISTRICT_ALIAS)
    base["crop"] = base.crop.str.strip().map(lambda crop: CROP_ALIAS.get(crop.casefold(), crop))
    base["season"] = base.season.str.strip().str.title().replace({
        "Whole Year": "Whole Year", "Zaid": "Summer", "Autumn": "Autumn", "Winter": "Winter",
    })
    base["year"] = pd.to_numeric(base.year, errors="raise").astype(int)
    base["yield_kg_ha"] = pd.to_numeric(base.yield_kg_ha, errors="raise")
    base["category"] = base.crop.map(CATEGORY).fillna("horticulture_or_other")
    base["geography_comparable"] = base.district.isin(set(DISTRICTS) - SPLIT_AFFECTED)
    base["duplicate_key"] = base.duplicated(KEY, keep=False)
    base["metric_target_available"] = np.isfinite(base.yield_kg_ha) & base.yield_kg_ha.ge(0)
    base["status_eligible"] = base.estimate_status.isin(["final", "fully_revised", "unspecified_archive"])
    base["model_eligible"] = (
        base.geography_comparable & ~base.duplicate_key & base.metric_target_available
        & base.status_eligible & pd.Series(list(zip(base.season, base.crop)), index=base.index).isin(CALENDARS)
    )
    return base.sort_values(KEY).reset_index(drop=True)


def calendar_date(year, day, start):
    return pd.Timestamp(f"{year + int(day < start and day[:2] in ('01', '02'))}-{day}")


def build_calendar(years):
    records = []
    for (season, crop), (pre, start, *cutoffs) in CALENDARS.items():
        for year in years:
            season_start = calendar_date(year, start, start)
            for stage, cutoff in zip(STAGES, [pre, *cutoffs]):
                issue_date = calendar_date(year, cutoff, start)
                records.append({
                    "crop": crop, "season": season, "year": year, "stage": stage,
                    "issue_date": issue_date, "weather_start": season_start,
                    "observed_through": issue_date - pd.Timedelta(days=7),
                })
    return pd.DataFrame(records)


def read_daily(data_root: Path, names):
    # Reuse the projection and boundary logic of the audited maize baseline.
    sys.path.insert(0, str(ROOT / "Model_Yield"))
    from features import district_shapes

    geometries = district_shapes(names)
    project = Transformer.from_crs(4326, 7755, always_xy=True).transform
    panels = []
    for prefix, (filename, variable, expected_unit) in WEATHER.items():
        path, = (data_root / "imd_karnataka").glob(f"{filename}*.nc")
        with h5py.File(path) as source:
            group = source[variable]
            if group["time"].attrs["units"] != b"days since 1990-01-01" or group[variable].attrs["units"] != expected_unit:
                raise ValueError(f"Unexpected time or measurement units in {path.name}")
            dates = pd.to_datetime(group["time"][:], unit="D", origin="1990-01-01")
            if not dates.equals(pd.date_range(dates.min(), dates.max(), freq="D")):
                raise ValueError(f"Missing or duplicate timestamps in {path.name}")
            lat, lon = group["lat"][:], group["lon"][:]
            values = group[variable][:].reshape(len(dates), -1).astype(float)
        invalid = values < 0 if prefix == "rain" else (values < -50) | (values > 65)
        values[invalid | ~np.isfinite(values)] = np.nan
        dx, dy = np.diff(lon)[0] / 2, np.diff(lat)[0] / 2
        cells = [transform(project, box(x-dx, y-dy, x+dx, y+dy)) for y in lat for x in lon]
        frames = []
        for name, geometry in geometries.items():
            weights = np.array([geometry.intersection(cell).area / geometry.area for cell in cells])
            coverage = np.isfinite(values) @ weights
            valid = coverage >= 0.5
            daily = np.divide(np.nansum(values * weights, axis=1), coverage,
                              out=np.full(len(dates), np.nan), where=valid)
            frames.append(pd.DataFrame({"district": name, "date": dates, prefix: daily}))
        panels.append(pd.concat(frames).set_index(["district", "date"]))
    return pd.concat(panels, axis=1).sort_index()


def longest(mask):
    return int(mask.groupby((~mask).cumsum()).sum().max())


def weather_windows(calendar, daily):
    windows = calendar.loc[calendar.stage.ne("pre_sowing"),
                           ["year", "weather_start", "observed_through"]].drop_duplicates()
    results = []
    for district, frame in daily.groupby(level="district"):
        frame = frame.droplevel("district")
        for year, start, end in windows.itertuples(index=False, name=None):
            window = frame.loc[start:end]
            days = (end - start).days + 1
            if len(window) != days or window.isna().any().any():
                continue
            rain = window.rain
            wet = rain.ge(1)
            results.append({
                "district": district, "year": year, "weather_start": start, "observed_through": end,
                "weather_rain_mm": rain.sum(), "weather_wet_days": int(wet.sum()),
                "weather_longest_dry_days": longest(~wet), "weather_longest_wet_days": longest(wet),
                "weather_tmin_c": window.tmin.mean(), "weather_tmax_c": window.tmax.mean(),
                "weather_peak_tmax_c": window.tmax.max(),
            })
    weather = pd.DataFrame(results).sort_values("year")
    window_keys = [weather.weather_start.dt.strftime("%m-%d"), weather.observed_through.dt.strftime("%m-%d")]
    for name in ["weather_rain_mm", "weather_tmax_c"]:
        normals = weather.groupby([weather.district, *window_keys])[name].transform(
            lambda series: series.shift().expanding(min_periods=8).mean())
        weather[f"{name}_anomaly"] = weather[name] - normals
    return weather


def historical_features(keys, labels):
    """Exact-calendar lags, with an explicit two-year label availability assumption."""
    keyed = labels.set_index(KEY).yield_kg_ha
    lagged = {}
    for lag in range(2, 7):
        earlier = keys.assign(year=keys.year - lag)
        lagged[lag] = keyed.reindex(pd.MultiIndex.from_frame(earlier)).to_numpy()
    lags = pd.DataFrame(lagged, index=keys.index)
    result = keys.copy()
    result["lag2_yield_kg_ha"] = lags[2]
    result["rolling3_yield_kg_ha"] = lags[[2, 3, 4]].mean(axis=1).where(lags[[2, 3, 4]].count(axis=1).ge(2))
    result["rolling5_yield_kg_ha"] = lags.mean(axis=1).where(lags.count(axis=1).ge(3))
    return result


def run(legacy, data_root, output, recent=None):
    output.mkdir(parents=True, exist_ok=True)
    master = read_master(legacy, recent)
    master.to_csv(output / "master_yield.csv", index=False)
    metric = master.loc[master.model_eligible]
    legacy_names = (master.loc[master.geography_comparable & master.source_row.notna()]
                    .drop_duplicates("district").set_index("district").district_reported.to_dict())
    daily = read_daily(data_root, sorted(legacy_names.values()))
    daily = daily.rename(index={label: district for district, label in legacy_names.items()}, level="district")
    years = list(range(int(master.year.min()) - 7, max(2025, int(master.year.max())) + 1))
    calendar = build_calendar(years)
    covariates = weather_windows(calendar, daily)
    available = metric[[*KEY, "category", "yield_kg_ha", "estimate_status"]]
    history = historical_features(available[KEY], metric)
    panel = available.merge(history, on=KEY, validate="one_to_one").merge(
        calendar, on=["crop", "season", "year"], validate="many_to_many")
    weather_keys = ["district", "year", "weather_start", "observed_through"]
    panel = panel.merge(covariates, on=weather_keys, how="left", validate="many_to_one")
    eligible = panel.stage.eq("pre_sowing") | panel.weather_rain_mm.notna()
    common = panel.loc[eligible].groupby(KEY).stage.nunique()
    complete = common[common.eq(len(STAGES))].reset_index()[KEY]
    panel = panel.merge(complete, on=KEY, validate="many_to_one").sort_values(["stage", *KEY])
    panel.to_csv(output / "model_panel.csv", index=False)
    # Require an observed two-year lag to establish district/crop support for inference.
    # Forecast-year actuals may be blank and never enter the model inputs.
    active = available[GROUP].drop_duplicates().merge(
        pd.DataFrame({"year": range(int(master.year.min()), max(2025, int(master.year.max())) + 1)}),
        how="cross",
    )
    inputs = historical_features(active, metric)
    inputs = inputs.loc[inputs.lag2_yield_kg_ha.notna()].merge(
        calendar, on=["crop", "season", "year"], validate="many_to_many",
    ).merge(covariates, on=weather_keys, how="left", validate="many_to_one")
    inputs = inputs.loc[inputs.stage.eq("pre_sowing") | inputs.weather_rain_mm.notna()].copy()
    inputs["category"] = inputs.crop.map(CATEGORY)
    observed = master.loc[~master.duplicate_key & master.metric_target_available, [*KEY, "yield_kg_ha", "estimate_status"]]
    inputs.merge(observed, on=KEY, how="left", validate="many_to_one").sort_values(
        ["stage", *KEY],
    ).to_csv(output / "inference_inputs.csv", index=False)
    summary = panel.groupby(["stage", "crop", "season"], observed=True).agg(
        observations=("year", "size"), districts=("district", "nunique"),
        years=("year", "nunique"), first_year=("year", "min"), last_year=("year", "max"),
    ).reset_index()
    summary.to_csv(output / "model_coverage.csv", index=False)
    metadata = {
        "master_rows": len(master), "master_districts": int(master.district.nunique()),
        "master_crop_labels": int(master.crop.nunique()),
        "latest_master_year": int(master.year.max()),
        "metric_target_rows": int(master.metric_target_available.sum()),
        "retained_zero_yields": int(master.yield_kg_ha.eq(0).sum()),
        "duplicate_key_rows": int(master.duplicate_key.sum()),
        "unknown_district_rows": int(master.district.isna().sum()),
        "model_distinct_key_rows": len(complete), "staged_rows": len(panel),
        "latest_model_year": int(panel.year.max()), "model_districts": int(panel.district.nunique()),
        "split_affected_districts": sorted(SPLIT_AFFECTED),
        "stage_counts": panel.stage.value_counts().to_dict(),
    }
    (output / "data_audit.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--legacy", type=Path, default=ROOT / "Model_Yield/outputs/yield_clean.csv")
    cli.add_argument("--data-root", type=Path, default=ROOT / "datasets/raw")
    cli.add_argument("--recent", type=Path, help="Normalized district-level APY only")
    cli.add_argument("--output", type=Path, default=HERE / "data/processed")
    arguments = cli.parse_args()
    run(arguments.legacy, arguments.data_root, arguments.output, arguments.recent)
