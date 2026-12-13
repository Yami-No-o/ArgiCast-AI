# Later-season check of the frozen maize model

The maize dashboard's existing rainfall-timing XGBoost estimates were generated before the district APY download. This check matches all 42 saved estimates to newly acquired observations in 21 districts for each of 2023–24 and 2024–25. It also evaluates the existing simple baseline, the same district's recorded Kharif maize yield two years earlier. Both columns in the comparison use the same district-year rows. Publication status is unspecified in the mirror. The old prediction uses observed weather through September 30, so this is a later-season retrospective check.

| Crop year | Rows | XGBoost MAE (kg/ha) | Lag-2 MAE (kg/ha) | XGBoost RMSE (kg/ha) | Lag-2 RMSE (kg/ha) | XGBoost R² | Lag-2 R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023–24 | 21 | 1,063 | 886 | 1,963 | 1,634 | 0.174 | 0.428 |
| 2024–25 | 21 | 424 | 579 | 570 | 954 | 0.238 | −1.131 |
| Pooled | 42 | 743 | 732 | 1,445 | 1,338 | 0.182 | 0.300 |

The benchmark shows substantial year-to-year instability. Bengaluru Urban's 2023–24 row reports 521.82 ha, 6,128.29 tonnes, and a yield of 11,744 kg/ha. Production divided by area supports the reported value at its rounding precision. The estimate was 4,003 kg/ha. This large miss remains in the score and merits source-level verification. Overall WAPE is 22.66% for XGBoost and 22.32% for lag-2. The pooled signed error, predicted minus observed, is −330 kg/ha for XGBoost and +113 kg/ha for lag-2.

For Bagalkot the frozen estimate and newly reported observation are 2,910 and 3,892 kg/ha in 2023–24, and 5,008 and 4,190 kg/ha in 2024–25. The raw source IDs for these comparisons are included below.

Run `python -m karnataka_yield.score_frozen_maize` from the workspace to produce the [matched cases](../data/legacy_maize_recent_check.csv) and [full metrics](../data/legacy_maize_recent_check.json). [District data source and licence](sources.md)
