"""Checks on the 84 King Street building data and geometry (standard library only)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import building  # noqa: E402

D = building.DATA
v = building.v


class Building(unittest.TestCase):
    def test_sources_exist(self):
        known = {s["id"] for s in json.loads((ROOT / "sources/manifest.json").read_text())["sources"]}
        used = set()

        def walk(n):
            if isinstance(n, dict):
                if isinstance(n.get("source"), str):
                    used.add(n["source"])
                for x in n.values():
                    walk(x)
            elif isinstance(n, list):
                for x in n:
                    walk(x)
        walk(D)
        self.assertLessEqual(used, known)

    def test_piers_span_the_lot_in_near_equal_bays(self):
        p = v(D["bays"]["pier_x"])
        self.assertEqual(len(p) - 1, v(D["bays"]["count"]))
        self.assertAlmostEqual(p[-1], v(D["lot"]["width"]), places=2)
        bays = [b - a for a, b in zip(p, p[1:])]
        self.assertLess(max(bays) - min(bays), 1.5)

    def test_scale_check_street_door_is_a_standard_width(self):
        door = next(o for o in D["openings"] if o["id"] == "street-door")
        self.assertTrue(3.0 <= door["width"] <= 3.6)

    def test_room_fits_between_second_floor_and_parapet(self):
        h = D["heights"]
        room_ceiling = v(h["second_floor"]) + 16.5  # documented clear height (AES Fig. 7)
        self.assertLess(room_ceiling, v(h["roof"]))
        self.assertLess(v(h["roof"]), v(h["parapet_top_high"]))
        self.assertLess(v(h["ground_opening_head"]), v(h["second_floor"]))
        self.assertLess(v(h["second_floor"]), v(h["upper_window_sill"]))

    def test_openings_sit_between_piers_and_do_not_overlap(self):
        parts, holes, roof = building.geometry()
        piers = [d for _, _, k, d in parts if k == "pier"]
        for hid, st, kind, (a, b, z0, z1) in holes:
            self.assertLess(a, b, hid)
            self.assertLess(z1, roof, hid)
            for pa, pb, _, _ in piers:
                self.assertFalse(a < pb and pa < b, f"{hid} cuts pier at {pa:.1f}-{pb:.1f} ft")
        for i, (h1, _, _, r1) in enumerate(holes):
            for h2, _, _, r2 in holes[i + 1:]:
                overlap = r1[0] < r2[1] and r2[0] < r1[1] and r1[2] < r2[3] and r2[2] < r1[3]
                self.assertFalse(overlap, (h1, h2))


if __name__ == "__main__":
    unittest.main()


class ViewerFile(unittest.TestCase):
    def test_viewer_building_json_is_current(self):
        path = ROOT / "viewer" / "building.json"
        before = path.read_text()
        building.viewer_json()
        self.assertEqual(path.read_text(), before, "run tools/building.py")
