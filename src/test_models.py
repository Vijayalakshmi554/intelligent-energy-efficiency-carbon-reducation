import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
from pydantic import ValidationError

import pandas as pd

from src.main import (
    BASE_DIR,
    DATASET_FILE,
    EFFICIENT_MAX_WH,
    EMISSION_FACTOR_KG_PER_KWH,
    NORMAL_MAX_WH,
    PredictionInput,
    classify_efficiency,
    get_latest_readings,
    get_summary,
    health_check,
    model,
    predict_energy,
)

# Typical (median) conditions in the training dataset; the model predicts ~79.8 Wh (Normal) here.
TYPICAL_INPUT = {
    "lights": 0, "T1": 21.6, "RH_1": 39.7, "T2": 20.0, "RH_2": 40.5, "T3": 22.1, "RH_3": 38.5,
    "T4": 20.7, "RH_4": 38.4, "T5": 19.4, "RH_5": 49.1, "T6": 7.3, "RH_6": 55.3, "T7": 20.0,
    "RH_7": 34.9, "T8": 22.1, "RH_8": 42.4, "T9": 19.4, "RH_9": 40.9, "T_out": 6.9,
    "Press_mm_hg": 756.1, "RH_out": 83.7, "Windspeed": 3.7, "Visibility": 40, "Tdewpoint": 3.4,
    "hour": 12, "minute": 20, "day_of_week": 3, "is_weekend": 0,
}


PREDICTION_INPUT = {
    "lights": 20,
    "T1": 21.5,
    "RH_1": 40,
    "T2": 20.5,
    "RH_2": 40,
    "T3": 21,
    "RH_3": 40,
    "T4": 20,
    "RH_4": 40,
    "T5": 20,
    "RH_5": 50,
    "T6": 10,
    "RH_6": 50,
    "T7": 20,
    "RH_7": 40,
    "T8": 20,
    "RH_8": 50,
    "T9": 20,
    "RH_9": 50,
    "T_out": 10,
    "Press_mm_hg": 760,
    "RH_out": 60,
    "Windspeed": 3,
    "Visibility": 40,
    "Tdewpoint": 6,
    "hour": 18,
    "minute": 0,
    "day_of_week": 4,
    "is_weekend": 0,
}


class EnergyApiTests(unittest.TestCase):
    def test_health_check(self):
        self.assertEqual(health_check(), {"status": "healthy"})

    def test_summary_contains_dataset_totals(self):
        summary = get_summary()

        self.assertGreater(summary["total_readings"], 0)
        self.assertGreaterEqual(summary["total_energy_kwh"], 0)
        self.assertGreaterEqual(summary["total_co2_kg"], 0)
        self.assertEqual(
            summary["anomalies"] + summary["normal_readings"],
            summary["total_readings"],
        )

    def test_latest_returns_at_most_ten_assessments(self):
        readings = get_latest_readings()

        self.assertGreater(len(readings), 0)
        self.assertLessEqual(len(readings), 10)
        self.assertTrue(
            {
                "date",
                "Appliances",
                "Energy_kWh",
                "CO2_kg",
                "Efficiency_Status",
                "Anomaly",
                "Recommendation",
            }.issubset(readings[0])
        )

    def test_prediction_returns_assessment(self):
        result = predict_energy(PredictionInput(**PREDICTION_INPUT))

        self.assertGreaterEqual(result["predicted_energy_wh"], 0)
        self.assertGreaterEqual(result["energy_kwh"], 0)
        self.assertGreaterEqual(result["estimated_co2_kg"], 0)
        self.assertIn(result["efficiency_status"], {"Efficient", "Normal", "High"})
        self.assertIsInstance(result["anomaly"], bool)
        self.assertTrue(result["recommendation"])

    def test_prediction_clamps_negative_model_output(self):
        with patch("src.main.model.predict", return_value=[-1]):
            result = predict_energy(PredictionInput(**PREDICTION_INPUT))

        self.assertEqual(result["predicted_energy_wh"], 0)
        self.assertEqual(result["energy_kwh"], 0)
        self.assertEqual(result["estimated_co2_kg"], 0)

    def test_prediction_input_requires_all_model_features(self):
        with self.assertRaises(ValidationError):
            PredictionInput(lights=20)

    def test_linear_regression_model_is_present_and_loadable(self):
        model_path = Path(BASE_DIR) / "models" / "linear_regression_model.pkl"
        model = joblib.load(model_path)
        self.assertGreater(model.n_features_in_, 0)


    # --- calculation and classification checks -------------------------------------------
    def predict(self, **changes):
        return predict_energy(PredictionInput(**{**TYPICAL_INPUT, **changes}))

    def test_prediction_matches_model_output(self):
        frame = pd.DataFrame([TYPICAL_INPUT])[list(model.feature_names_in_)]
        expected = round(max(0.0, float(model.predict(frame)[0])), 2)
        self.assertEqual(self.predict()["predicted_energy_wh"], expected)

    def test_prediction_changes_with_inputs(self):
        self.assertNotEqual(self.predict()["predicted_energy_wh"], self.predict(lights=20)["predicted_energy_wh"])

    def test_co2_uses_energy_and_emission_factor(self):
        result = self.predict(lights=20)
        self.assertAlmostEqual(result["energy_kwh"], result["predicted_energy_wh"] / 1000, places=4)
        self.assertAlmostEqual(result["estimated_co2_kg"], result["predicted_energy_wh"] / 1000 * EMISSION_FACTOR_KG_PER_KWH, places=4)

    def test_all_three_statuses_are_produced(self):
        efficient, normal, high = self.predict(T3=21.0), self.predict(), self.predict(lights=20)
        self.assertEqual(efficient["efficiency_status"], "Efficient")
        self.assertEqual(normal["efficiency_status"], "Normal")
        self.assertEqual(high["efficiency_status"], "High")
        self.assertLessEqual(efficient["predicted_energy_wh"], 50)
        self.assertTrue(50 < normal["predicted_energy_wh"] <= 100)
        self.assertGreater(high["predicted_energy_wh"], 100)

    def test_classification_boundaries(self):
        self.assertEqual(classify_efficiency(0), "Efficient")
        self.assertEqual(classify_efficiency(50), "Efficient")
        self.assertEqual(classify_efficiency(50.01), "Normal")
        self.assertEqual(classify_efficiency(100), "Normal")
        self.assertEqual(classify_efficiency(100.01), "High")

    def test_thresholds_are_dataset_quartiles(self):
        appliances = pd.read_csv(DATASET_FILE, usecols=["Appliances"])["Appliances"]
        self.assertEqual(appliances.quantile(0.25), EFFICIENT_MAX_WH)
        self.assertEqual(appliances.quantile(0.75), NORMAL_MAX_WH)

    def test_anomaly_flag(self):
        self.assertTrue(self.predict(lights=50, hour=19)["anomaly"])
        self.assertFalse(self.predict()["anomaly"])

    def test_summary_counts_use_same_classification(self):
        summary = get_summary()
        self.assertEqual(sum(summary["efficiency_status"].values()), summary["total_readings"])
        self.assertTrue(all(summary["efficiency_status"][k] > 0 for k in ("Efficient", "Normal", "High")))

    def test_recommendations_follow_status_and_inputs(self):
        efficient, normal, high, anomaly = self.predict(T3=21.0), self.predict(), self.predict(lights=20), self.predict(lights=50, hour=19)
        self.assertIn("Efficient", efficient["recommendation"])
        self.assertIn("Normal", normal["recommendation"])
        self.assertIn("High", high["recommendation"])
        self.assertIn("anomaly", anomaly["recommendation"])
        self.assertTrue(any("Lighting" in r for r in high["recommendations"]))
        self.assertFalse(any("Lighting" in r for r in normal["recommendations"]))
        self.assertTrue(any("evening peak" in r for r in anomaly["recommendations"]))
        for result in (efficient, normal, high, anomaly):
            self.assertEqual(len(result["recommendations"]), len(set(result["recommendations"])))
            self.assertLessEqual(len(result["recommendations"]), 4)

    def test_out_of_range_inputs_are_flagged(self):
        result = self.predict(T3=15)
        self.assertIn("T3", result["out_of_range_features"])
        self.assertTrue(any("outside the range" in r for r in result["recommendations"]))

    def test_weekend_must_match_day_of_week(self):
        with self.assertRaises(ValidationError):
            PredictionInput(**{**TYPICAL_INPUT, "day_of_week": 6, "is_weekend": 0})
        PredictionInput(**{**TYPICAL_INPUT, "day_of_week": 6, "is_weekend": 1})

    def test_humidity_must_be_a_percentage(self):
        with self.assertRaises(ValidationError):
            PredictionInput(**{**TYPICAL_INPUT, "RH_1": 140})


if __name__ == "__main__":
    unittest.main()
