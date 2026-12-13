"""Score previously published maize estimates against the new APY snapshot."""

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from .recent_sources import DATA, RECENT, write_csv

ROOT = DATA.parents[1]
LEGACY = ROOT / "Model_Yield"
OUTPUT = DATA / "legacy_maize_recent_check.csv"


def maize_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [r for r in csv.DictReader(handle)
                if r["crop"] == "Maize" and r["season"] == "Kharif"]


def scores(pairs):
    actual = [observed for observed, predicted in pairs]
    residuals = [predicted - observed for observed, predicted in pairs]
    squares = [delta**2 for delta in residuals]
    absolute = list(map(abs, residuals))
    variability = sum((value - statistics.mean(actual))**2 for value in actual)
    return dict(
        rows=len(pairs),
        mae_kg_ha=statistics.mean(absolute),
        rmse_kg_ha=math.sqrt(statistics.mean(squares)),
        r2=1 - sum(squares) / variability if variability else None,
        wape_percent=100 * sum(absolute) / sum(actual),
        bias_kg_ha=statistics.mean(residuals),
    )


def run():
    code = (LEGACY / "frontend" / "dist" / "recent.js").read_text(encoding="utf-8")
    prefix = "const recentPredictions = "
    if not code.startswith(prefix) or not code.strip().endswith(";"):
        raise ValueError("Unexpected saved dashboard prediction file")
    frozen = json.loads(code.strip()[len(prefix):-1])
    observations = {(r["district"], int(r["year"])): r for r in maize_rows(RECENT)}
    history = {(r["district"], int(r["year"])): 1000 * float(r["yield_value"])
               for r in maize_rows(LEGACY / "outputs" / "yield_clean.csv")
               if r["yield_unit"] == "Yield (Tonne/Hectare)"}
    evidence = []
    for district, year, prediction in frozen:
        source = observations[(district, year)]
        observed = float(source["yield_kg_ha"])
        predicted = prediction * 1000
        evidence.append(dict(
            district=district, year=year, recorded_kg_ha=observed,
            legacy_xgboost_kg_ha=predicted, lag2_kg_ha=history[(district, year - 2)],
            legacy_error_kg_ha=predicted - observed, source=source["source"],
            source_row_id=source["source_row_id"], estimate_status=source["estimate_status"],
        ))
    write_csv(OUTPUT, evidence, list(evidence[0]))
    grouped = defaultdict(list)
    for row in evidence:
        grouped[row["year"]].append(row)
    grouped["pooled"] = evidence
    result = {str(key): {
        candidate: scores([(r["recorded_kg_ha"], r[candidate]) for r in rows])
        for candidate in ("legacy_xgboost_kg_ha", "lag2_kg_ha")
    } for key, rows in grouped.items()}
    OUTPUT.with_suffix(".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
