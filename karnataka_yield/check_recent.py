"""Score the frozen Colab model against separately tagged 2023–24/2024–25 APY."""
import argparse
from pathlib import Path

import pandas as pd

from .modeling import metrics, predict


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inputs", type=Path, required=True)
    cli.add_argument("--benchmark", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    frame = pd.read_csv(args.inputs)
    recent = frame.loc[frame.year.isin([2023, 2024]) & frame.yield_kg_ha.notna()]
    scores, predictions = [], []
    for stage, split in recent.groupby("stage"):
        if not (args.benchmark / stage / "model.joblib").exists():
            continue
        output = pd.DataFrame(predict(split.to_dict("records"), args.benchmark, stage))
        output["stage"] = stage
        output["recorded_kg_ha"] = split.yield_kg_ha.to_numpy()
        output["recorded_estimate_status"] = split.estimate_status.to_numpy()
        predictions.append(output)
        for (year, status), batch in output.groupby(["year", "recorded_estimate_status"]):
            score = metrics(batch.recorded_kg_ha.to_numpy(), batch.predicted_kg_ha.to_numpy())
            covered = batch.recorded_kg_ha.between(batch.low_kg_ha, batch.high_kg_ha)
            scores.append({"stage": stage, "year": year, "recorded_estimate_status": status,
                           "interval_coverage": covered.mean(), **score})
    if not predictions:
        raise ValueError("No recent labelled rows and completed stage artifacts overlap.")
    args.output.mkdir(parents=True, exist_ok=True)
    pd.concat(predictions).to_csv(args.output / "recent_predictions.csv", index=False)
    summary = pd.DataFrame(scores)
    summary.to_csv(args.output / "recent_metrics.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
