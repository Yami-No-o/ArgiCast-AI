# Colab benchmark results

The quick benchmark tested 544 district–crop–season rows per stage from crop years 2021–22 and 2022–23. It compared Ridge, histogram gradient boosting and Extra Trees, then compared all five architectures with the algorithm selected by chronological validation. Extra Trees was selected at every stage.

| Stage | Selected architecture | MAE (kg/ha) | RMSE (kg/ha) | R² | Macro WAPE | Coverage of nominal 80% interval | Mean interval width (kg/ha) |
|---|---|---:|---:|---:|---:|---:|---:|
| Pre-sowing | Shared model with crop adjustments | 346.54 | 447.94 | 0.824 | 25.32% | 70.77% | 1,010.62 |
| Early | Crop-category models | 342.04 | 463.04 | 0.812 | 24.08% | 71.88% | 994.60 |
| Mid-season | Crop-category models | 328.41 | 449.28 | 0.823 | 23.22% | 75.18% | 1,019.23 |
| Pre-harvest | Crop-category models | 316.20 | 433.55 | 0.835 | 22.26% | 75.74% | 987.10 |

The five-year rolling historical mean had a test MAE of **265.37 kg/ha** and the two-year persistence baseline had **272.69 kg/ha** on the same observations. Both beat every selected Extra Trees model on MAE. The two-year baseline also achieved lower macro WAPE at **18.35%**. Report the benchmark advantage and the interval undercoverage alongside the headline R². R² here pools crops with different typical yields.

The original maize model was independently checked against 42 newly sourced district yields for 2023–24 and 2024–25. It had pooled MAE of **743 kg/ha** compared with **732 kg/ha** for two-year persistence. The source gives no per-row final/provisional designation. [Detailed older-model check](legacy_maize_recent_check.md)

The [fitted benchmark archive](../karnataka_yield_benchmark.zip) contains the four model bundles and the detailed evaluation tables from the Colab rerun. Its SHA-256 digest is `83ab9414a7e7fd81cb1b9d3a74bbffbbc92297920b0affceb0cb1bb6f0910f77`. The reproducible notebook and source can regenerate these artifacts. [Executed benchmark](https://colab.research.google.com/drive/1LDaMHRhyfVfJsxm3yyU3vHHB3Vltq0q_)
