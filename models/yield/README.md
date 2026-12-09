# Karnataka Kharif maize yield

The XGBoost pipeline estimates district-level Kharif maize yield in tonnes per hectare for 21 Karnataka districts using weather through September 30, ENSO, and recorded maize yield from two years earlier.

| File | Use |
|---|---|
| [karnataka_kharif_maize_xgboost.pkl](artifacts/karnataka_kharif_maize_xgboost.pkl) | Trained rainfall-timing model with preprocessing included. |
| [model_metadata.json](artifacts/model_metadata.json) | Input column names, supported districts, and training library versions. |
| [prediction_example.json](artifacts/prediction_example.json) | Example input, expected prediction, and recorded yield. |
| [weather_results.zip](evaluation/weather_results.zip) | Complete evaluation export for the original and rainfall-timing models, including predictions, scores, charts, and the comparison table. |
| [MODEL_REPORT.md](evaluation/MODEL_REPORT.md) | Lab report covering data, methods, evaluation, and the soil experiment. |

## Use the trained model

Load the pipeline with joblib in Python and pass a pandas DataFrame with the columns listed in the metadata. Use scikit-learn 1.6.1 and XGBoost 3.4.1 to match the training environment. The prediction example provides a sample request and expected result.

## Read the evaluation results

Extract the ZIP and open **rain_timing/** for the selected model. Its **yield_predictions.csv** contains actual and predicted values. Filter to XGBoost and the test split for 63 comparisons across 21 districts. **yield_metrics.csv** contains the validation and test scores. The updated model achieved a test MAE of **0.678 t/ha**.

The **original/** folder contains the earlier experiment with a single monsoon rainfall total. The **comparison.csv** at the root compares both rainfall setups.
