"""Check evaluation invariants without fitting on the local machine."""

import unittest

import numpy as np
import pandas as pd

from karnataka_yield import modeling as m


def panel():
    rows = [
        {
            "district": f"District {district}", "crop": "Maize",
            "season": "Kharif", "category": "Cereals", "year": year,
            m.TARGET: 2000 + district,
        }
        for year in range(1998, 2023)
        for district in range(8)
    ]
    return pd.DataFrame(rows)


class ModelingChecks(unittest.TestCase):
    def test_predictor_allowlist_excludes_current_season_outcomes(self):
        frame = panel().assign(
            area_ha=500, production_kg=500000, weather_rain_mm=600,
            lag2_yield_kg_ha=1500, stage="early",
        )
        self.assertEqual(
            m.numeric_features(frame), ["year", "weather_rain_mm", "lag2_yield_kg_ha"]
        )

    def test_temporal_and_rolling_folds_observe_release_lag(self):
        folds, train, calibration, test = m.temporal_splits(panel(), [2021, 2022], quick=True)
        self.assertTrue({kind for kind, *_ in folds} == {"expanding", "rolling10"})
        for protocol, year, fitting, validation in folds:
            self.assertLessEqual(fitting.year.max(), year - m.LABEL_LAG)
            self.assertEqual(set(validation.year), {year})
            if protocol == "rolling10":
                self.assertLessEqual(fitting.year.nunique(), 10)
        self.assertLessEqual(train.year.max(), calibration.year.min() - m.LABEL_LAG)
        self.assertLessEqual(calibration.year.max(), test.year.min() - m.LABEL_LAG)
        self.assertTrue(m.supported_pairs(train).supported.all())

    def test_zero_yield_contributes_except_to_mape(self):
        result = m.metrics(np.array([0, 2000]), np.array([300, 2000]))
        self.assertEqual(result["n"], 2)
        self.assertEqual(result["mape_n"], 1)
        self.assertEqual(result["mae_kg_ha"], 150)
        self.assertEqual(result["wape_percent"], 15)

    def test_interval_bounds_and_empirical_segment_report(self):
        data = panel()
        train = data.query("year <= 2016")
        calibration = data.query("year in [2018, 2019]")
        model_guess = np.full(len(calibration), 2050)
        uncertainty = m.build_intervals(train, calibration, model_guess)
        lower, upper = m.add_intervals(calibration, uncertainty, model_guess)
        self.assertTrue((lower <= model_guess).all())
        self.assertTrue((upper >= model_guess).all())
        predictions = m.predictions(calibration, model_guess, "example", "test")
        predictions["low_kg_ha"], predictions["high_kg_ha"] = lower, upper
        report = m.grouped_report(predictions)
        self.assertTrue(report.interval_coverage.between(0, 1).all())

    def test_rainfall_extremes_thresholds_use_training_only(self):
        data = panel()
        data["weather_rain_mm_anomaly"] = np.where(data.year.ge(2020), 999, data.year - 1998)
        fit = data.query("year < 2020")
        test = data.query("year >= 2020")
        predictions = m.predictions(test, np.ones(len(test)), "example", "test")
        labels = m.add_rainfall_segments(fit, data, predictions)
        self.assertEqual(set(labels.rainfall_segment), {"high_rainfall"})


if __name__ == "__main__":
    unittest.main()
