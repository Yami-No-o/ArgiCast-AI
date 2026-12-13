# Karnataka multi-crop yield research

This workspace adds a district-level multi-crop research system beside the original maize project. It predicts kilograms per hectare for supported crop-season pairs. Entered farm area scales the district estimate to a production scenario.

## What is available

- [Legacy maize audit](docs/LEGACY_AUDIT.md) with reproduced metrics, coverage, leakage checks and data gaps.
- [Crop inventory](docs/CROP_INVENTORY.md) with calendar evidence and crop coverage.
- [Measured Colab results](docs/BENCHMARK_RESULTS.md) with architecture results, historical baselines and interval coverage.
- [Source register](docs/sources.md) with recent publication status and attribution.
- [Data dictionary and validation protocol](docs/METHODS.md).
- The statewide observation master, modelling panel, inference records and [exploratory analysis](data/processed/eda/) under `data/processed/`.
- Four-stage Colab benchmark, prediction API and English/Kannada dashboard.

The observation master contains 34,968 records, 62 crop labels and all 31 district labels. The modelling panel contains 6,263 unique district–crop–season–years and 25,052 stage rows, spanning 23 boundary-comparable districts and 14 crop-season combinations. The 2023–24 and 2024–25 publications remain separately tagged because their estimate status is unspecified. The model panel ends in 2022–23.

## Reproduce the project

Use Python 3.11 or later from the workspace root. The checked-in processed snapshot runs the app and benchmark directly. Rebuilding it from raw inputs requires the legacy project under `Model_Yield/` and the IMD and NWIC files from the source register.

```bash
python -m pip install -r karnataka_yield/requirements.txt
python Model_Yield/prepare.py
python -m karnataka_yield.prepare --recent karnataka_yield/data/recent_apy.csv
python -m karnataka_yield.eda
python -m unittest discover -s karnataka_yield/tests -v
```

The normalized recent CSV includes the source labels and unit metadata. The source register describes how to regenerate it. Restore the original IMD grids and NWIC boundary ZIP to their existing paths before rebuilding weather features.

Build a self-contained hosted notebook for the retrospective benchmark. Pass `--quick` for the initial three-algorithm pass or omit it for the larger seeded search.

```bash
python -m karnataka_yield.build_colab --quick --test-year 2021 --test-year 2022
```

Open `Karnataka_Yield_Benchmark.ipynb` in Google Colab and run its first two cells, then its download cell. Extract the export so that `karnataka_yield/benchmark/stage_summary.csv` and each stage subfolder sit under the same benchmark directory. Use the scikit-learn version in each saved stage's `metadata.json` when serving fitted pipelines.

```bash
python -m karnataka_yield.diagnostics karnataka_yield/benchmark --boundaries datasets/reference/district_boundaries.zip
python -m karnataka_yield.compare_legacy --legacy Model_Yield/weather_results/rain_timing/yield_predictions.csv --stage-dir karnataka_yield/benchmark/pre_harvest --output karnataka_yield/benchmark/pre_harvest
python -m karnataka_yield.check_recent --inputs karnataka_yield/data/processed/inference_inputs.csv --benchmark karnataka_yield/benchmark --output karnataka_yield/benchmark/recent
```

## API and farmer dashboard

Download [the fitted benchmark ZIP](karnataka_yield_benchmark.zip) and extract it into `karnataka_yield/benchmark/`. Each of the four stage directories in the archive contains `model.joblib` and `metadata.json`, and the archive also includes the evaluation tables.

```bash
python -m zipfile -e karnataka_yield/karnataka_yield_benchmark.zip karnataka_yield/benchmark
python -m uvicorn karnataka_yield.api:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/` for the bilingual interface or `/docs` for the API schema. The backend reads archived district inputs for the selected crop, year and stage. A stage without fitted artifacts displays the historical median as a reference and leaves the calibrated range unavailable. The area field is used only for the production calculation. The rainfall scenario changes the rainfall amount while holding other model inputs fixed.

The crop-year menu also offers planning scenarios for the current crop year and the following two seasons for supported districts and crops. These use a representative archived weather window and earlier district yields. If the two-year yield input is missing, the scenario uses the mean of up to five earlier available yields. Planning scenarios leave recorded yield and the calibrated interval blank.

## Release conditions

Treat the current comparison as retrospective research. Before farmer-facing deployment, confirm recent final district labels and issue dates, validate more genuinely unseen seasons, audit each crop's cutoffs locally, and review uncertainty and baseline performance by crop and region. See [limitations and next evidence](docs/METHODS.md#deployment-evidence).
