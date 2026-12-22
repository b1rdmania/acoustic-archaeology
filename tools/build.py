#!/usr/bin/env python3
"""Validate the evidence data and build viewer/model.json.

Usage: python3 tools/build.py [--check]
  --check  validate and compare with the built file; write nothing.
Exit 1 on any validation error or (with --check) a stale model.json.
"""
import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = "paradise-garage-1980"
OUT = ROOT / "viewer" / "model.json"

STATES = ("documented", "corroborated", "inferred", "unknown")
FT = 0.3048
UNITS = {  # unit -> (SI unit, factor)
    "m": ("m", 1.0), "mm": ("m", 0.001), "ft": ("m", FT), "in": ("m", 0.0254),
    "m2": ("m2", 1.0), "ft2": ("m2", FT ** 2),
    "m3": ("m3", 1.0), "ft3": ("m3", FT ** 3),
    "Hz": ("Hz", 1.0), "s": ("s", 1.0), "W": ("W", 1.0), "dB": ("dB", 1.0),
    "count": ("count", 1.0),
}
HEIGHT_KEY = {
    "levan": "body_height", "ultima": "height", "waldorf": "height", "klipsch": "height",
    "small-sub": "height", "unlabelled-cell": "height", "crossed-square": "height",
    "tweeter-array": "size",
}


def to_si(value, unit):
    if unit not in UNITS:
        raise ValueError(f"unknown unit {unit!r}")
    si_unit, factor = UNITS[unit]
    return round(value * factor, 6), si_unit


def load():
    j = lambda p: json.loads((ROOT / p).read_text())
    return {
        "sources": j("sources/manifest.json")["sources"],
        "equipment": j("data/equipment.json")["equipment"],
        "venue": j(f"data/venues/{SNAPSHOT}.json"),
        "signal": j(f"data/signal/{SNAPSHOT}.json"),
    }


# ---------- validation ----------

def is_param(d):
    return isinstance(d, dict) and "state" in d and ("value" in d or "placeholder" in d)


def check_refs(refs, sources, where, errs):
    for r in refs:
        src = sources.get(r.get("source"))
        if src is None:
            errs.append(f"{where}: unknown source {r.get('source')!r}")
        elif "loc" in r and r["loc"] not in src.get("locators", {}):
            errs.append(f"{where}: source {r['source']} has no locator {r['loc']!r}")


def check_param(p, sources, where, errs):
    st = p.get("state")
    if st not in STATES:
        errs.append(f"{where}: bad state {st!r}")
        return
    if st == "unknown":
        if p.get("value") is not None:
            errs.append(f"{where}: unknown value must be null")
        ph = p.get("placeholder")
        if ph is not None and ph.get("unit") not in UNITS:
            errs.append(f"{where}: placeholder unit {ph.get('unit')!r} invalid")
    else:
        if p.get("value") is None:
            errs.append(f"{where}: {st} value is missing")
        if not p.get("refs"):
            errs.append(f"{where}: {st} value has no source reference")
        if isinstance(p.get("value"), (int, float)) and p.get("unit") not in UNITS:
            errs.append(f"{where}: numeric value needs a valid unit, got {p.get('unit')!r}")
    check_refs(p.get("refs", []), sources, where, errs)


def walk(node, sources, where, errs):
    if is_param(node):
        check_param(node, sources, where, errs)
        return
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "refs":
                check_refs(v, sources, where, errs)
            else:
                walk(v, sources, f"{where}.{k}", errs)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, sources, f"{where}[{i}]", errs)


def validate(data):
    errs = []
    sources = {s["id"]: s for s in data["sources"]}
    if len(sources) != len(data["sources"]):
        errs.append("sources: duplicate id")
    eq = {e["id"]: e for e in data["equipment"]}
    if len(eq) != len(data["equipment"]):
        errs.append("equipment: duplicate id")
    for e in data["equipment"]:
        walk(e, sources, f"equipment.{e['id']}", errs)
        if not e.get("refs"):
            errs.append(f"equipment.{e['id']}: no source reference")
    v = data["venue"]
    walk(v, sources, "venue", errs)
    cal = v["plan_calibration"]["room_rect_px"]
    ids = set()
    for inst in v["instances"]:
        w = f"instance.{inst['id']}"
        if inst["id"] in ids:
            errs.append(f"{w}: duplicate id")
        ids.add(inst["id"])
        if inst["equipment"] not in eq:
            errs.append(f"{w}: unknown equipment {inst['equipment']!r}")
            continue
        x, y = inst["plan_px"]
        if not (cal["x0"] <= x <= cal["x1"] and cal["y0"] <= y <= cal["y1"]):
            errs.append(f"{w}: plan position outside the room outline")
        if inst.get("on") and inst["on"] not in {i["id"] for i in v["instances"]}:
            errs.append(f"{w}: stands on unknown instance {inst['on']!r}")
        if inst["equipment"] not in HEIGHT_KEY:
            errs.append(f"{w}: no height rule for {inst['equipment']}")
    s = data["signal"]
    walk(s, sources, "signal", errs)
    nodes = {n["id"]: n for n in s["nodes"]}
    if len(nodes) != len(s["nodes"]):
        errs.append("signal: duplicate node id")
    for n in s["nodes"]:
        if "equipment" in n and n["equipment"] not in eq:
            errs.append(f"signal.{n['id']}: unknown equipment {n['equipment']!r}")
    for a, b in s["edges"]:
        for end in (a, b):
            if end not in nodes:
                errs.append(f"signal edge {a}->{b}: unknown node {end!r}")
    for q in v.get("questions", []):
        check_refs(q.get("refs", []), sources, f"question.{q['id']}", errs)
    return errs


# ---------- build ----------

def si_param(p):
    """Return a copy of a param with an 'si' block (value or placeholder)."""
    out = copy.deepcopy(p)
    if isinstance(p.get("value"), (int, float)) and "unit" in p:
        val, unit = to_si(p["value"], p["unit"])
        out["si"] = {"value": val, "unit": unit}
    elif p.get("placeholder"):
        val, unit = to_si(p["placeholder"]["value"], p["placeholder"]["unit"])
        out["si"] = {"value": val, "unit": unit, "placeholder": True}
    return out


def convert(node):
    if is_param(node):
        return si_param(node)
    if isinstance(node, dict):
        return {k: convert(v) for k, v in node.items()}
    if isinstance(node, list):
        return [convert(v) for v in node]
    return node


def r4(x):
    return round(x, 4)


def plan_to_m(px, py, cal):
    r = cal["room_rect_px"]
    u = (px - r["x0"]) / (r["x1"] - r["x0"]) - 0.5
    v = (py - r["y0"]) / (r["y1"] - r["y0"]) - 0.5
    return u * cal["x_span_ft"] * FT, v * cal["y_span_ft"] * FT


def build(data):
    errs = validate(data)
    if errs:
        raise ValueError("\n".join(errs))
    v = data["venue"]
    cal = v["plan_calibration"]
    r = cal["room_rect_px"]
    sx = cal["x_span_ft"] * FT / (r["x1"] - r["x0"])
    sy = cal["y_span_ft"] * FT / (r["y1"] - r["y0"])
    eq = {e["id"]: convert(e) for e in data["equipment"]}

    room = convert(v["room"])
    W = cal["x_span_ft"] * FT
    L = cal["y_span_ft"] * FT
    H = room["height"]["si"]["value"]

    instances = []
    for inst in v["instances"]:
        e = eq[inst["equipment"]]
        x, z = plan_to_m(*inst["plan_px"], cal)
        hp = e["params"][HEIGHT_KEY[inst["equipment"]]]
        h = hp["si"]["value"]
        out = {
            "id": inst["id"],
            "equipment": inst["equipment"],
            "position": [r4(x), 0.0, r4(z)],
            "rot_deg": inst.get("rot_deg", 0),
            "states": {"position": "inferred", "footprint": "inferred", "height": hp["state"]},
            "refs": [{"source": "aes1980", "loc": "fig4"}],
        }
        if "note" in inst:
            out["note"] = inst["note"]
        if inst.get("elevation"):
            ep = e["params"][inst["elevation"]]
            out["position"][1] = r4(ep["si"]["value"])
            out["states"]["elevation"] = ep["state"]
            out["size"] = [r4(h), r4(h), r4(h)]
            out["states"]["footprint"] = hp["state"]
            out["refs"].append(ep["refs"][0])
        else:
            fw, fd = inst["footprint_px"]
            # footprint px measured along the glyph's own axes; scale by the mean plan scale
            s = (sx + sy) / 2
            out["size"] = [r4(fw * s), r4(h), r4(fd * s)]
        if inst.get("extension"):
            # 8 ft mouth extension fitted (Fig. 3): the cabinet is drawn as wide as the mouth, across its depth axis
            mw = e["params"]["mouth_width"]
            out["size"][2] = r4(mw["si"]["value"])
            out["refs"].append({"source": "aes1980", "loc": "fig3"})
        instances.append(out)

    # cabinets standing on another cabinet (Fig. 3: Ultima on Levan), placed side by side across its depth axis
    by_id = {i["id"]: i for i in instances}
    for inst, out in zip(v["instances"], instances):
        if not inst.get("on"):
            continue
        base = by_id[inst["on"]]
        r = math.radians(base["rot_deg"])
        off = inst.get("slot", 0) * out["size"][0] / 2
        out["position"] = [r4(base["position"][0] - off * math.sin(r)), r4(base["size"][1]),
                           r4(base["position"][2] + off * math.cos(r))]
        out["rot_deg"] = base["rot_deg"]
        out["on"] = base["id"]
        out["states"]["elevation"] = "inferred"
        out["refs"].append({"source": "aes1980", "loc": "fig3"})

    features = []
    for f in v["features"]:
        ff = convert(f)
        ff["outline_m"] = [[r4(c) for c in plan_to_m(px, py, cal)] for px, py in f["outline_px"]]
        features.append(ff)

    weakest = lambda states: max(states, key=STATES.index)
    for i in instances:
        i["state"] = weakest(i["states"].values())

    model = {
        "generated_by": "tools/build.py",
        "snapshot": {k: v[k] for k in ("id", "venue", "address", "space", "configuration", "date_range", "frame", "refs")},
        "room": {**room, "box_m": [r4(W), r4(H), r4(L)]},
        "building": convert(v["building"]),
        "history": convert(v.get("history", {})),
        "photo_matches": convert(v.get("photo_matches", [])),
        "plan_calibration": cal,
        "acoustics": convert(v["acoustics"]),
        "features": features,
        "instances": instances,
        "not_modelled": v["not_modelled"],
        "questions": v["questions"],
        "equipment": [eq[k] for k in sorted(eq)],
        "signal": data["signal"],
        "sources": data["sources"],
        "states": list(STATES),
    }
    return json.dumps(model, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main():
    data = load()
    errs = validate(data)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        sys.exit(1)
    text = build(data)
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            print("viewer/model.json is stale: run python3 tools/build.py", file=sys.stderr)
            sys.exit(1)
        print("ok: data valid, model.json current")
        return
    OUT.write_text(text)
    m = json.loads(text)
    counts = {}
    for i in m["instances"]:
        counts[i["state"]] = counts.get(i["state"], 0) + 1
    print(f"wrote {OUT.relative_to(ROOT)}: {len(m['instances'])} objects, weakest-state counts {counts}")


if __name__ == "__main__":
    main()
