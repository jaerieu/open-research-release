"""Unit tests for maglev offline verification bundle (stdlib only)."""
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

import check

HERE = Path(__file__).resolve().parent


class TestMaglevBundle(unittest.TestCase):
    def test_polyhedral_isotropy(self):
        for n in (6, 12, 20, 32):
            u = check.geometry(n)
            self.assertEqual(len(u), n)
            for a in range(3):
                self.assertAlmostEqual(sum(v[a] for v in u), 0.0, places=9)
                for b in range(3):
                    self.assertAlmostEqual(sum(v[a] * v[b] for v in u), (n / 3.0) if a == b else 0.0, places=9)

    def test_boundary_dt_contact_flip(self):
        ang99 = math.asin(0.99) * 180.0 / math.pi
        az99 = 99 * 2.3999632297
        r50 = check.simulate(20, 1, 0.10, ang99, 50e-6, az99)
        r25 = check.simulate(20, 1, 0.10, ang99, 25e-6, az99)
        self.assertFalse(r50["hit"])
        self.assertTrue(r25["hit"])
        self.assertAlmostEqual(r50["max"], 1.9069291477539654, places=7)

    def test_check_matches_results_json(self):
        out = subprocess.check_output([sys.executable, "-B", "check.py"], cwd=HERE, text=True)
        got = json.loads(out)
        expected = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(got, expected)

    def test_falsification_and_rank_deferral_invariants(self):
        res = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(res["physical_plant_measurements"], 0)
        self.assertFalse(res["cfd_3d_executed"])
        self.assertLess(res["reproduction"]["overall_numeric_max_abs_diff"], 1e-7)
        for k in ("C_LD0.5_sp1.0", "C_LD1.0_sp1.0", "C_LD2.0_sp1.0"):
            self.assertFalse(res["fan_1kw_3000rpm"][k]["rank_valid"])
            self.assertEqual(res["fan_1kw_3000rpm"][k]["validity"], "BEMT_OUT_OF_RANGE_RANK_DEFERRED")
        self.assertTrue(res["fan_1kw_3000rpm"]["D_LD0.6_sp0.5"]["rank_valid"])
        noisy = res["controller_ablation_0p08Ns_untuned"]["noisy_5um_100us_8pct"]
        self.assertGreater(noisy["DOB_vs_PID_ratio"], 3.0)
        self.assertGreater(noisy["Theta_surrogate_vs_PID_ratio"], 2.5)
        mats = res["zq_compute_ryzen3500u_1thread"]["matrices"]
        self.assertLess(mats["128x128"]["FP32_AVX2_mean_us"], mats["128x128"]["ZQ_TMAC_Q3_full_mean_us"])
        self.assertLess(mats["256x256"]["ZQ_TMAC_Q3_full_mean_us"], mats["256x256"]["FP32_AVX2_mean_us"])


if __name__ == "__main__":
    unittest.main()
