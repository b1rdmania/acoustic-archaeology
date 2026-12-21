"""Exports are derived from the model and must match it. Standard library only."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import export  # noqa: E402

M = export.model()
FILES = export.render(M)
W, H, L = M["room"]["box_m"]


def dxf_entities(text, kind):
    rows = text.split("\n")
    return sum(1 for i in range(0, len(rows) - 1, 2) if rows[i] == "0" and rows[i + 1] == kind)


class Exports(unittest.TestCase):
    def test_committed_exports_current(self):
        for name, data in FILES.items():
            want = data.encode() if isinstance(data, str) else data
            self.assertEqual((export.OUT_DIR / name).read_bytes(), want, f"{name} is stale: run tools/export.py")

    def test_render_is_deterministic(self):
        self.assertEqual(export.render(M), FILES)

    def test_plan_has_room_and_every_floor_mark(self):
        plan = FILES["plan.dxf"]
        self.assertTrue(plan.startswith("0\nSECTION") and plan.endswith("EOF\n"))
        hung = sum(1 for i in M["instances"] if i["position"][1] > 0)
        floor = len(M["instances"]) - hung
        self.assertEqual(dxf_entities(plan, "CIRCLE"), hung)
        # 4 room edges + stage edges + 4 per floor cabinet + 2 dimension lines
        stage = len(M["features"][0]["outline_m"])
        self.assertEqual(dxf_entities(plan, "LINE"), 4 + stage + 4 * floor + 2)
        for st in ("DOCUMENTED", "INFERRED", "UNKNOWN"):
            self.assertIn(f"\n8\n{st}\n", plan)

    def test_obj_room_matches_model_box(self):
        vs = [tuple(map(float, r.split()[1:])) for r in FILES["room.obj"].split("\n") if r.startswith("v ")]
        room = vs[:24]  # six room quads come first
        for axis, span in ((0, W), (1, H), (2, L)):
            vals = [v[axis] for v in room]
            self.assertAlmostEqual(max(vals) - min(vals), span, places=3)
        groups = [r for r in FILES["room.obj"].split("\n") if r.startswith("g src_")]
        self.assertEqual(len(groups), len(M["instances"]))

    def test_room_faces_point_inward(self):
        for name, q in export.room_faces(W, H, L).items():
            a, b, c = q[0], q[1], q[2]
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            centre = [sum(p[i] for p in q) / 4 for i in range(3)]
            to_mid = [(H / 2 if i == 1 else 0) - centre[i] for i in range(3)]
            self.assertGreater(sum(n[i] * to_mid[i] for i in range(3)), 0, name)

    def test_alpha_reproduces_measured_t60(self):
        a = json.loads(FILES["acoustics.json"])
        for b in a["bands"]:
            t60 = 0.049 * a["volume_ft3"] / (b["mean_alpha"] * a["surface_area_ft2"])
            self.assertAlmostEqual(t60, b["t60_s"], delta=0.02 * b["t60_s"])

    def test_3d_dxf_inside_room(self):
        rows = FILES["model3d.dxf"].split("\n")
        self.assertGreater(dxf_entities(FILES["model3d.dxf"], "3DFACE"), 6 + 6 * len(M["instances"]) - 1)
        zs = [float(rows[i + 1]) for i in range(0, len(rows) - 1, 2) if rows[i] in ("30", "31", "32", "33")]
        self.assertAlmostEqual(min(zs), 0.0, places=3)
        self.assertAlmostEqual(max(zs), H, places=3)

    def test_stl_size_and_scale(self):
        data = FILES["print-1to100.stl"]
        n = struct.unpack("<I", data[80:84])[0]
        self.assertEqual(len(data), 84 + 50 * n)
        xs, ys, zs = [], [], []
        for k in range(n):
            vals = struct.unpack("<12f", data[84 + 50 * k: 84 + 50 * k + 48])
            for j in range(3):
                xs.append(vals[3 + 3 * j]); ys.append(vals[4 + 3 * j]); zs.append(vals[5 + 3 * j])
        self.assertAlmostEqual(max(xs) - min(xs), W * 10 + 4, places=2)   # 2 mm walls both sides
        self.assertAlmostEqual(max(ys) - min(ys), L * 10 + 4, places=2)
        self.assertAlmostEqual(max(zs), H * 10, places=2)


if __name__ == "__main__":
    unittest.main()
