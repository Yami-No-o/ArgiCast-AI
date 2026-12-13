"""Compare the selected model with legacy maize predictions on matching cases."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .catalog import DISTRICT_ALIAS
from .modeling import TARGET, metrics


def compare(legacy_path, stage_dir, output):
    stage_dir = Path(stage_dir)
    metadata = json.loads((stage_dir / "metadata.json").read_text(encoding="utf-8"))
    current = pd.read_csv(stage_dir / "predictions.csv")
    current = current.loc[
        current.partition.eq("test")
        & current.method.eq(metadata["architecture"])
        & current.crop.str.casefold().eq("maize")
        & current.season.str.casefold().eq("kharif"),
        ["district", "year", TARGET, "predicted_kg_ha"],
    ]
    legacy = pd.read_csv(legacy_path).query("algorithm == 'XGBoost' and split == 'test'").copy()
    legacy["district"] = legacy.district.str.strip().str.casefold().map(DISTRICT_ALIAS)
    legacy["legacy_observed_kg_ha"] = 1000 * legacy.actual_t_ha
    legacy["legacy_predicted_kg_ha"] = 1000 * legacy.predicted_t_ha
    merged = current.merge(
        legacy[["district", "year", "legacy_observed_kg_ha", "legacy_predicted_kg_ha"]],
        how="inner", on=["district", "year"], validate="one_to_one",
    )
    merged["matched_observed_yield"] = np.isclose(merged[TARGET], merged.legacy_observed_kg_ha, atol=5, rtol=0)
    comparable = merged.loc[merged.matched_observed_yield]
    destination = Path(output)
    destination.mkdir(parents=True, exist_ok=True)
    merged.to_csv(destination / "legacy_maize_overlap.csv", index=False)
    summary = {
        "new_test_rows": len(current),
        "legacy_test_rows": len(legacy),
        "same_district_year": len(merged),
        "same_observed_yield_within_5_kg_ha": len(comparable),
        "matched_years": sorted(int(year) for year in comparable.year.unique()),
        "protocol": "Retrospective common-case comparison. Training spans and predictor cutoffs differ. The legacy model uses weather through September 30.",
    }
    if not comparable.empty:
        summary["legacy_xgboost"] = metrics(comparable[TARGET], comparable.legacy_predicted_kg_ha)
        summary["new_model"] = metrics(comparable[TARGET], comparable.predicted_kg_ha)
    (destination / "legacy_maize_comparison.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, required=True)
    parser.add_argument("--stage-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.legacy, args.stage_dir, args.output), indent=2))
