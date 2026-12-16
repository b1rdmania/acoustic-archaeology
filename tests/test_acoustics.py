"""Run: uv run --with numpy python3 -m unittest discover -s tests -v
Skipped when numpy is not installed."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import numpy as np
    import acoustics as A
except ImportError:  # pragma: no cover
    np = None
import build  # noqa: E402


@unittest.skipIf(np is None, "numpy not installed")
class Acoustics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.load()
        cls.model = json.loads(build.build(cls.data))
        W, H, L = cls.model["room"]["box_m"]
        cls.dims = (W, H, L)
        cls.N, cls.fn = A.modes(W, H, L, 120)
        cls.eps = np.prod(np.where(cls.N == 0, 1.0, 2.0), axis=1)

    def test_lowest_axial_mode(self):
        W, H, L = self.dims
        self.assertAlmostEqual(self.fn.min(), A.C / (2 * L), places=6)

    def test_mode_count_near_theory(self):
        # Weyl: N(f) ~ 4 pi V f^3 / (3 c^3) + pi S f^2 / (4 c^2) + Ltot f / (8 c)
        W, H, L = self.dims
        f, c = 120, A.C
        V, S, Lt = W * H * L, 2 * (W * H + W * L + H * L), 4 * (W + H + L)
        weyl = 4 * np.pi * V * f ** 3 / (3 * c ** 3) + np.pi * S * f ** 2 / (4 * c ** 2) + Lt * f / (8 * c)
        self.assertLess(abs(len(self.fn) - weyl) / weyl, 0.1)

    def test_reciprocity(self):
        W, H, L = self.dims
        Lv = np.array(self.dims)
        a, b = np.array([[3.0, 1.2, 4.0]]), np.array([[12.0, 1.6, 20.0]])
        args = (self.N, self.fn, self.eps, W * H * L, Lv)
        p1 = A.field(*args, a, np.ones(1), b, 50, 2.5)
        p2 = A.field(*args, b, np.ones(1), a, 50, 2.5)
        self.assertLess(abs(p1[0] - p2[0]) / abs(p1[0]), 1e-9)

    def test_t60_calibration_hits_target(self):
        t = A.t60_prediction(self.data["venue"])
        for m in t["mountings"].values():
            self.assertAlmostEqual(m["t60_s"][t["bands_hz"].index(1000)], 1.0, places=2)

    def test_t60_judge_bass_stays_high(self):
        # Paper: after the first installation T60 was still too high at 63 and 125 Hz.
        t = A.t60_prediction(self.data["venue"])
        i = t["bands_hz"].index(125)
        for m in t["mountings"].values():
            self.assertGreater(m["t60_s"][i], 1.5)

    def test_built_file_current(self):
        out = json.loads((ROOT / "viewer" / "acoustics.json").read_text())
        self.assertEqual(out["t60_prediction"], json.loads(json.dumps(A.t60_prediction(self.data["venue"]))))
        self.assertEqual(out["layout_test"], json.loads(json.dumps(A.layout_test(self.model))))


if __name__ == "__main__":
    unittest.main()
