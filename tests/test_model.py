"""Run: python3 -m unittest discover -s tests -v"""
import copy
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

DATA = build.load()


def errs_after(mutate):
    d = copy.deepcopy(DATA)
    mutate(d)
    return build.validate(d)


def eqp(d, eid):
    return next(e for e in d["equipment"] if e["id"] == eid)["params"]


class Units(unittest.TestCase):
    def test_conversions(self):
        self.assertEqual(build.to_si(1, "ft"), (0.3048, "m"))
        self.assertEqual(build.to_si(12, "in"), (0.3048, "m"))
        self.assertAlmostEqual(build.to_si(1, "ft2")[0], 0.09290304)
        self.assertAlmostEqual(build.to_si(1, "ft3")[0], 0.028316847, places=6)
        self.assertEqual(build.to_si(800, "Hz"), (800, "Hz"))
        self.assertEqual(build.to_si(2500, "mm"), (2.5, "m"))

    def test_unknown_unit_rejected(self):
        with self.assertRaises(ValueError):
            build.to_si(1, "furlong")

    def test_invalid_unit_in_data_caught(self):
        e = errs_after(lambda d: eqp(d, "levan")["mouth_width"].update(unit="feet"))
        self.assertTrue(any("valid unit" in x for x in e), e)


class Provenance(unittest.TestCase):
    def test_real_data_valid(self):
        self.assertEqual(build.validate(DATA), [])

    def test_documented_without_ref_caught(self):
        e = errs_after(lambda d: eqp(d, "levan")["mouth_width"].pop("refs"))
        self.assertTrue(any("no source reference" in x for x in e), e)

    def test_unknown_source_caught(self):
        e = errs_after(lambda d: eqp(d, "waldorf")["crossover"]["refs"][0].update(source="nope"))
        self.assertTrue(any("unknown source" in x for x in e), e)

    def test_bad_locator_caught(self):
        e = errs_after(lambda d: eqp(d, "waldorf")["crossover"]["refs"][0].update(loc="fig99"))
        self.assertTrue(any("no locator" in x for x in e), e)

    def test_unknown_with_value_caught(self):
        e = errs_after(lambda d: eqp(d, "ultima")["depth"].update(value=1.2))
        self.assertTrue(any("must be null" in x for x in e), e)

    def test_bad_state_caught(self):
        e = errs_after(lambda d: eqp(d, "ultima")["width"].update(state="probable"))
        self.assertTrue(any("bad state" in x for x in e), e)

    def test_question_refs_checked(self):
        e = errs_after(lambda d: d["venue"]["questions"][0]["refs"].append({"source": "ghost"}))
        self.assertTrue(any("unknown source" in x for x in e), e)

    def test_no_internal_horn_geometry_invented(self):
        # No source gives a fold geometry: nothing in the data may claim one.
        # Exterior sizes may be sourced; internal paths may not, until a drawing turns up.
        for e in DATA["equipment"]:
            for k, p in e["params"].items():
                if k in ("fold_path", "path_length") or k.startswith("internal"):
                    self.assertEqual(p["state"], "unknown", f"{e['id']}.{k}")
            self.assertFalse(any(k.startswith("internal") and e["params"][k].get("value") for k in e["params"]))


class Room(unittest.TestCase):
    room = DATA["venue"]["room"]

    def test_volume_matches_printout(self):
        L, W, H = (self.room[k]["value"] for k in ("length", "width", "height"))
        self.assertAlmostEqual(L * W * H, self.room["volume"]["value"], places=1)

    def test_surface_matches_printout(self):
        L, W, H = (self.room[k]["value"] for k in ("length", "width", "height"))
        self.assertAlmostEqual(2 * (L * W + L * H + W * H), self.room["surface_area"]["value"], places=1)

    def test_dance_floor_area_consistent(self):
        L, W = self.room["length"]["value"], self.room["width"]["value"]
        stated = DATA["venue"]["building"]["dance_floor_area"]["value"]
        self.assertLess(abs(L * W - stated) / stated, 0.01)

    def test_calibration_uses_documented_dims(self):
        cal = DATA["venue"]["plan_calibration"]
        self.assertEqual(sorted([cal["x_span_ft"], cal["y_span_ft"]]),
                         sorted([self.room["length"]["value"], self.room["width"]["value"]]))

    def test_sabine_printout(self):
        a = DATA["venue"]["acoustics"]["t60_measured"]
        V = self.room["volume"]["value"]
        for t, present, add in zip(a["t60_s"], a["present_sabins_ft2"], a["sabins_to_add_ft2"]):
            self.assertAlmostEqual(0.049 * V / t, present, delta=0.01)
            self.assertAlmostEqual(0.049 * V / 1.0 - present, add, delta=0.02)


class Model(unittest.TestCase):
    model = json.loads(build.build(DATA))

    def test_reproducible(self):
        self.assertEqual(build.build(DATA), build.build(copy.deepcopy(DATA)))

    def test_built_file_current(self):
        self.assertEqual(build.OUT.read_text(), build.build(DATA), "run python3 tools/build.py")

    def test_room_box_metres(self):
        W, H, L = self.model["room"]["box_m"]
        self.assertAlmostEqual(W, 59 * 0.3048, places=3)
        self.assertAlmostEqual(L, 84.2 * 0.3048, places=3)
        self.assertAlmostEqual(H, 16.5 * 0.3048, places=3)

    def test_objects_inside_room(self):
        W, H, L = self.model["room"]["box_m"]
        for i in self.model["instances"]:
            x, y, z = i["position"]
            self.assertLessEqual(abs(x), W / 2, i["id"])
            self.assertLessEqual(abs(z), L / 2, i["id"])
            self.assertLessEqual(y + i["size"][1], H + 1e-6, i["id"])

    def test_tweeters_at_documented_height(self):
        for i in self.model["instances"]:
            if i["equipment"] == "tweeter-array":
                self.assertAlmostEqual(i["position"][1], 9 * 0.3048, places=4)
                self.assertEqual(i["states"]["elevation"], "documented")

    def test_placeholder_geometry_flagged(self):
        for i in self.model["instances"]:
            self.assertIn(i["states"]["height"], build.STATES)
            if i["states"]["height"] == "unknown":
                self.assertEqual(i["state"], "unknown")

    def test_fig4_glyph_scale_matches_independent_levan_size(self):
        # Judge from outside the paper: Fitlin (2006) gives the base W bin as about 54 x 46 in.
        # If Fig. 4 is drawn near scale, the calibrated L glyph should land within 10 %.
        lv = next(e for e in DATA["equipment"] if e["id"] == "levan")["params"]
        w_in, d_in = lv["width"]["value"] * 0.0254, lv["depth"]["value"] * 0.0254
        for i in self.model["instances"]:
            if i["equipment"] == "levan":
                self.assertLess(abs(i["size"][0] - w_in) / w_in, 0.10, i["id"])
                if "fig3" in [r.get("loc") for r in i["refs"]]:
                    continue  # drawn with the 8 ft extension, wider than the base bin
                self.assertLess(abs(i["size"][2] - d_in) / d_in, 0.10, i["id"])

    def test_fig4_glyph_counts(self):
        # Pins the transcription of Fig. 4. If a count changes, update the questions too.
        c = Counter(i["equipment"] for i in self.model["instances"])
        self.assertEqual(c, Counter({"levan": 4, "ultima": 6, "waldorf": 4, "klipsch": 2, "small-sub": 3,
                                     "tweeter-array": 6, "unlabelled-cell": 4}))

    def test_no_cabinets_overlap(self):
        # Standing cabinets that share height must not occupy the same floor area.
        import export
        floor = [i for i in self.model["instances"] if not export.hung(i)]
        def area(p):
            return abs(sum(p[k][0] * p[(k + 1) % len(p)][1] - p[(k + 1) % len(p)][0] * p[k][1] for k in range(len(p)))) / 2
        def clip(subj, clipper):
            out = subj
            for k in range(len(clipper)):
                a, b = clipper[k], clipper[(k + 1) % len(clipper)]
                side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
                inp, out = out, []
                for j in range(len(inp)):
                    p, q = inp[j], inp[(j + 1) % len(inp)]
                    if side(q) >= 0:
                        if side(p) < 0:
                            out.append(cut(p, q, a, b))
                        out.append(q)
                    elif side(p) >= 0:
                        out.append(cut(p, q, a, b))
                if not out:
                    return []
            return out
        def cut(p, q, a, b):
            x1, y1, x2, y2, x3, y3, x4, y4 = *p, *q, *a, *b
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
        def ccw(p):
            return p if sum(p[k][0] * p[(k + 1) % len(p)][1] - p[(k + 1) % len(p)][0] * p[k][1] for k in range(len(p))) > 0 else p[::-1]
        for a in range(len(floor)):
            for b in range(a + 1, len(floor)):
                A, B = floor[a], floor[b]
                (a0, a1), (b0, b1) = export.y_range(A), export.y_range(B)
                if min(a1, b1) - max(a0, b0) <= 1e-3:
                    continue
                inter = clip(ccw(export.footprint(A)), ccw(export.footprint(B)))
                self.assertLess(area(inter) if len(inter) > 2 else 0, 1e-3, (A["id"], B["id"]))

    def test_count_mismatches_have_questions(self):
        qs = {q["id"] for q in self.model["questions"]}
        self.assertTrue({"q-ultima-count", "q-small-sub-count", "q-klipsch-count"} <= qs)

    def test_every_source_cited_or_listed_for_reading(self):
        cited = set()
        def walk(n):
            if isinstance(n, dict):
                if "source" in n and isinstance(n["source"], str):
                    cited.add(n["source"])
                for v in n.values():
                    walk(v)
            elif isinstance(n, list):
                for v in n:
                    walk(v)
        walk({k: v for k, v in self.model.items() if k != "sources"})
        uncited = {s["id"] for s in self.model["sources"]} - cited
        # Sources not yet tied to a value must at least be read or flagged as a lead.
        for s in self.model["sources"]:
            if s["id"] in uncited:
                self.assertTrue(s.get("review_note"), s["id"])


class Signal(unittest.TestCase):
    s = DATA["signal"]

    def test_every_transducer_reachable_from_a_turntable(self):
        adj = {}
        for a, b in self.s["edges"]:
            adj.setdefault(a, []).append(b)
        seen, stack = set(), ["tt1"]
        while stack:
            n = stack.pop()
            if n not in seen:
                seen.add(n)
                stack.extend(adj.get(n, []))
        for n in self.s["nodes"]:
            if n["kind"] == "transducer":
                self.assertIn(n["id"], seen, n["id"])

    def test_house_transducer_totals_match_block_diagram(self):
        tot = Counter()
        for n in self.s["nodes"]:
            if n.get("equipment"):
                tot[n["equipment"]] += n["count"]
        self.assertEqual(tot["levan"], 4)
        self.assertEqual(tot["waldorf"], 4)
        self.assertEqual(tot["klipsch"], 4)
        self.assertEqual(tot["small-sub"], 4)
        self.assertEqual(tot["tweeter-array"], 6)

    def test_crossover_bands_monotonic(self):
        for name, (lo, hi) in self.s["crossover"]["bands_hz"].items():
            self.assertLess(lo, hi, name)


if __name__ == "__main__":
    unittest.main()
