# Karnataka Kharif maize yield

Predict district-level maize yield in tonnes per hectare using observations through September 30. The selected rainfall-timing model is XGBoost. Test MAE was 0.678 t/ha, RMSE 0.944 t/ha and R² 0.288 for 2020–2022. The separate soil experiment reduced validation error in two of four years.

## Get the fitted model

Download weather_results.zip from the final output of the [executed rainfall notebook](https://colab.research.google.com/drive/1-5ZJd6TtbvD_UH9ABzLH-kV5-M4p6sbn). If access is unavailable, open notebooks/Rainfall_Timing_Colab.ipynb in hosted Colab and run all cells. The data are embedded. Extract the rain_timing directory into models/yield/artifacts/. The trained binary is distributed through that export.

## Frontend integration

For the results graph, read rain_timing/yield_predictions.csv. Filter algorithm to XGBoost and split to test. Plot actual_t_ha and predicted_t_ha grouped by district and year. Expect 21 districts and 63 test rows. Use yield_metrics.csv for the summary cards.

For live inference load the trusted pipeline once on the Python backend. Install pandas, joblib, scikit-learn and xgboost, matching the training versions in yield_feature_metadata.json. The yield_demo.json file includes a complete sample request in features and the expected response in predicted_yield_t_ha.

    import joblib
    import pandas as pd

    model = joblib.load("models/yield/artifacts/rain_timing/yield_model.pkl")

    def predict_yield(features):
        frame = pd.DataFrame([features], columns=model.feature_names_in_)
        return {"predicted_yield_t_ha": float(model.predict(frame)[0])}

Validate required keys and allowed district names against yield_feature_metadata.json before calling the function. Inputs include district, June–July and August–September rainfall totals (mm), longest consecutive dry spell (days below 1 mm), mean daily minimum and maximum temperatures (°C), mean MJJ/JJA ONI (°C), and observed district maize yield two years earlier (t/ha). Use the exact keys from the demo. Soil, price predictions and weather-model predictions are outside this model's input contract.
