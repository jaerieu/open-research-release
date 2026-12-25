import json
from pathlib import Path
import unittest
from metrics import verify


class AggregateTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("aggregates.json").read_text())

    def test_expected(self):
        expected = json.loads(Path(__file__).with_name("summary.json").read_text())
        self.assertEqual(verify(self.data), expected)

    def test_missing_sample(self):
        self.data["intervals"]["mobile"]["n"] -= 1
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_bad_interval(self):
        self.data["intervals"]["mobile"]["interval_histogram_ms"]["0"] = 1
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_wrong_timing(self):
        self.data["intervals"]["wearable_A"]["reported_jitter_ms"] = 0.043
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_wrong_regime(self):
        self.data["llm_cpu"]["host"][0]["backends"] = "GPU"
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_changed_event_size(self):
        self.data["event"]["tier0_payload_bytes"] *= 2
        with self.assertRaises(ValueError):
            verify(self.data)


if __name__ == "__main__":
    unittest.main()
