#!/usr/bin/env python3
"""Build the 84 King Street building: the street front in detail, the rest as massing,
with the main room placed inside (placeholder position).

Usage: uv run --python 3.12 --with cadquery python3 tools/building.py

Reads data/venues/paradise-garage-building.json. Writes, in exports/paradise-garage-1980/:
  building.step   solid assembly (Fusion 360, SolidWorks, FreeCAD, Onshape)
  building.glb    the same for Blender and web viewers
  facade.svg      street elevation, coloured by evidence state

CAD frame: metres, Z up. X along King Street (left to right seen from the street),
Y into the lot, Z up. Each part is named <id>-<state>.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export  # noqa: E402

try:  # CadQuery only for the solids; geometry() and svg() need the standard library alone
    import cadquery as cq
    import export_step
except ImportError:
    cq = export_step = None

ROOT = export.ROOT
FT = 0.3048
DATA = json.loads((ROOT / "data/venues/paradise-garage-building.json").read_text())
RGB = {"documented": (0.92, 0.92, 0.89), "corroborated": (0.62, 0.72, 0.86),
       "inferred": (0.88, 0.54, 0.29), "unknown": (0.48, 0.48, 0.48)}
HEX = {"documented": "#e9e9e2", "corroborated": "#9eb7db", "inferred": "#e08a4a", "unknown": "#7a7a7a"}


def v(p):
    return p["value"]


def check_refs():
    known = {s["id"] for s in json.loads((ROOT / "sources/manifest.json").read_text())["sources"]}
    bad = []

    def walk(n):
        if isinstance(n, dict):
            if isinstance(n.get("source"), str) and n["source"] not in known:
                bad.append(n["source"])
            for x in n.values():
                walk(x)
        elif isinstance(n, list):
            for x in n:
                walk(x)
    walk(DATA)
    if bad:
        sys.exit(f"unknown sources: {sorted(set(bad))}")


def geometry():
    """Everything in feet, as plain data, shared by the CAD and the SVG."""
    H = DATA["heights"]
    piers = v(DATA["bays"]["pier_x"])
    W = v(DATA["lot"]["width"])
    bay = lambda n: (piers[n - 1], piers[n])
    pw = v(DATA["bays"]["pier_width"])
    parts = []  # (id, state, kind, data)

    roof = v(H["roof"])
    parts.append(("front-wall", "inferred", "box", (0, W, 0, roof)))

    # parapet profile, as an outline in (x, z) per section
    for sec in DATA["parapet"]:
        x0, x1 = bay(sec["bays"][0])[0], bay(sec["bays"][-1])[1]
        if sec["shape"] == "flat":
            top = H[sec["top"]]
            pts = [(x0, roof), (x1, roof), (x1, v(top)), (x0, v(top))]
            state = top["state"]
        else:
            s, c = v(H[sec["spring"]]), v(H[sec["crown"]])
            half, rise = (x1 - x0) / 2, c - s
            R = (half ** 2 + rise ** 2) / (2 * rise)
            cx, cz = (x0 + x1) / 2, c - R
            arc = [(cx + R * math.sin(t), cz + R * math.cos(t))
                   for t in [math.asin(half / R) * (k / 12 - 1) for k in range(25)]]
            pts = [(x0, roof), (x1, roof)] + arc[::-1]
            state = H[sec["crown"]]["state"]
        parts.append((f"parapet-bays-{sec['bays'][0]}-{sec['bays'][-1]}", state, "outline", pts))
        for k in range(sec.get("panels", 0)):
            b = bay(sec["bays"][0] + k) if sec["shape"] == "arch" else bay(sec["bays"][k])
            parts.append((f"ornament-bay-{sec['bays'][0] + k if sec['shape'] == 'arch' else sec['bays'][k]}", "corroborated",
                          "panel", (b[0] + pw / 2 + 1.5, b[1] - pw / 2 - 1.5, roof + 0.6, roof + 2.4)))

    def top_at(x):
        """Parapet height at x: the highest section outline touching x (a pier on a boundary takes the higher)."""
        best = roof
        for _, st, kind, d in parts:
            if kind != "outline":
                continue
            upper = sorted(p for p in d if p[1] > roof + 1e-9)
            for (xa, za), (xb, zb) in zip(upper, upper[1:]):
                if xa - 1e-6 <= x <= xb + 1e-6 and xb > xa:
                    best = max(best, za + (zb - za) * (x - xa) / (xb - xa))
        return best

    for i, x in enumerate(piers):
        a = max(0, x - pw / 2)
        b = min(W, x + pw / 2)
        parts.append((f"pier-{i}", DATA["bays"]["pier_x"]["state"], "pier", (a, b, 0, top_at(x) + 0.3)))

    holes = []
    for o in DATA["openings"]:
        if "bays" in o:
            for n in o["bays"]:
                b = bay(n)
                holes.append((f"{o['id']}-bay{n}", o["state"], o["kind"],
                              (b[0] + o["inset"] / 2 + pw / 2, b[1] - o["inset"] / 2 - pw / 2, o["z0"], o["z0"] + o["height"])))
        else:
            holes.append((o["id"], o["state"], o["kind"], (o["x0"], o["x0"] + o["width"], o["z0"], o["z0"] + o["height"])))
    return parts, holes, roof


def m(x):
    return x * FT


def cad():
    parts, holes, roof = geometry()
    t = v(DATA["wall_thickness"])
    W, D = v(DATA["lot"]["width"]), v(DATA["lot"]["depth"])
    asm = cq.Assembly(name="paradise-garage-84-king-st")
    col = lambda st, a=1.0: cq.Color(*RGB[st], a)

    def block(x0, x1, y0, y1, z0, z1):
        return cq.Workplane("XY").box(m(x1 - x0), m(y1 - y0), m(z1 - z0), centered=False).translate((m(x0), m(y0), m(z0)))

    for pid, st, kind, d in parts:
        if kind == "box":
            wall = block(d[0], d[1], 0, t, d[2], d[3])
            for hid, hst, hk, (a, b, z0, z1) in holes:
                wall = wall.cut(block(a, b, -1, t + 1, z0, z1))
            asm.add(wall, name=f"{pid}-{st}", color=col(st))
        elif kind == "outline":
            prof = (cq.Workplane("XZ").polyline([(m(x), m(z)) for x, z in d]).close().extrude(-m(t)))
            asm.add(prof, name=f"{pid}-{st}", color=col(st))
        elif kind == "panel":
            # relief panel in the wall's own colour, so it does not read as a window
            asm.add(block(d[0], d[1], -0.25, 0, d[2], d[3]), name=f"{pid}-{st}", color=cq.Color(0.95, 0.66, 0.42, 1))
        elif kind == "pier":
            asm.add(block(d[0], d[1], -0.6, t, d[2], d[3]), name=f"{pid}-{st}", color=col(st))

    glass = cq.Color(0.55, 0.7, 0.8, 0.45)
    for hid, hst, hk, (a, b, z0, z1) in holes:
        if hk == "window":
            asm.add(block(a, b, t * 0.6, t * 0.65, z0, z1), name=f"{hid}-{hst}", color=glass)
            nx = max(2, round((b - a) / 3.3))
            nz = max(2, round((z1 - z0) / 3.0))
            bars = None
            for k in range(1, nx):
                x = a + (b - a) * k / nx
                s = block(x - 0.08, x + 0.08, t * 0.55, t * 0.7, z0, z1)
                bars = s if bars is None else bars.union(s)
            for k in range(1, nz):
                z = z0 + (z1 - z0) * k / nz
                s = block(a, b, t * 0.55, t * 0.7, z - 0.08, z + 0.08)
                bars = bars.union(s)
            asm.add(bars, name=f"{hid}-mullions-{hst}", color=cq.Color(0.12, 0.12, 0.12, 1))
        else:
            asm.add(block(a, b, t * 0.5, t * 0.7, z0, z1), name=f"{hid}-{hst}", color=cq.Color(0.18, 0.18, 0.2, 1))

    mass = block(0, W, t, D, 0, roof)
    asm.add(mass, name="building-massing-inferred", color=col("inferred", 0.12))
    sf = v(DATA["heights"]["second_floor"])
    asm.add(block(0, W, t, D, sf - 1, sf), name="second-floor-slab-inferred", color=col("inferred", 0.18))

    # the main room, from the validated model, at its placeholder position
    mr = DATA["main_room"]
    cx, cy = m(v(mr["centre_x"])), m(v(mr["centre_y"]))
    z = m(sf)
    room = export_step_parts()
    for name, shape, c in room:
        asm.add(shape.translate((cx, cy, z)), name=f"room-{name}", color=c)

    out = export.OUT_DIR
    asm.export(str(out / "building.step"))
    asm.export(str(out / "building.glb"))
    return len(asm.children)


def export_step_parts():
    """The same solids export_step.py writes, returned instead of exported."""
    mm = export.model()
    W, H, L = mm["room"]["box_m"]
    hgt, hst = export.stage_height(mm)
    out = []
    rs = mm["room"]["height"]["state"]
    out.append((f"interior-{rs}", cq.Workplane("XY").box(W, L, H, centered=(True, True, False)), cq.Color(*RGB[rs], 0.15)))
    for feat in mm["features"]:
        out.append((f"{feat['id']}-height_{hst}", export_step.prism(feat["outline_m"], 0.0, hgt), cq.Color(*RGB[hst], 0.6)))
    for inst in mm["instances"]:
        y0, y1 = export.y_range(inst)
        out.append((f"{inst['id']}-{inst['equipment']}-{inst['state']}",
                    export_step.prism(export.footprint(inst), y0, y1), cq.Color(*RGB[inst["state"]], 1.0)))
    return out


def svg():
    parts, holes, roof = geometry()
    W = v(DATA["lot"]["width"])
    s = 9.0  # px per ft
    pad = 60
    top = 42
    Wpx, Hpx = W * s + 2 * pad + 90, top * s + 2 * pad + 60
    X = lambda x: pad + x * s
    Z = lambda z: pad + (top - z) * s
    el = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wpx:.0f}" height="{Hpx:.0f}" viewBox="0 0 {Wpx:.0f} {Hpx:.0f}" '
          f'font-family="Helvetica, Arial, sans-serif"><rect width="100%" height="100%" fill="#fff"/>']
    rect = lambda a, b, z0, z1, fill, stroke="#222", sw=1, op=1: el.append(
        f'<rect x="{X(a):.1f}" y="{Z(z1):.1f}" width="{(b - a) * s:.1f}" height="{(z1 - z0) * s:.1f}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"/>')
    for pid, st, kind, d in parts:
        if kind == "box":
            rect(*d, HEX[st], op=0.55)
        elif kind == "outline":
            pts = " ".join(f"{X(x):.1f},{Z(z):.1f}" for x, z in d)
            dash = ' stroke-dasharray="6 4"' if st == "unknown" else ""
            el.append(f'<polygon points="{pts}" fill="{HEX[st]}" fill-opacity="0.55" stroke="#222"{dash}/>')
    for pid, st, kind, d in parts:
        if kind == "pier":
            rect(*d, HEX[st], op=0.8)
        elif kind == "panel":
            rect(*d, "none", "#555", 1)
    for hid, st, kind, (a, b, z0, z1) in holes:
        dash = ' stroke-dasharray="6 4"' if st == "unknown" else ""
        el.append(f'<rect x="{X(a):.1f}" y="{Z(z1):.1f}" width="{(b - a) * s:.1f}" height="{(z1 - z0) * s:.1f}" '
                  f'fill="{"#cfdde6" if kind == "window" else "#333"}" stroke="{HEX[st] if st != "documented" else "#222"}" stroke-width="2.5"{dash}/>')
    el.append(f'<line x1="{X(-3):.1f}" y1="{Z(0):.1f}" x2="{X(W + 3):.1f}" y2="{Z(0):.1f}" stroke="#000" stroke-width="2"/>')
    # dimensions
    el.append(f'<text x="{X(W / 2):.1f}" y="{Z(0) + 28:.1f}" font-size="14" text-anchor="middle">100.83 ft (30.73 m) lot width, documented · 7 bays of 14.4 ft</text>')
    for z, lab in ((v(DATA["heights"]["parapet_top_high"]), "36.7 ft"), (roof, "roof ~32 ft"),
                   (v(DATA["heights"]["second_floor"]), "2nd floor ~14.5 ft")):
        el.append(f'<line x1="{X(W) + 6:.1f}" y1="{Z(z):.1f}" x2="{X(W) + 22:.1f}" y2="{Z(z):.1f}" stroke="#444"/>')
        el.append(f'<text x="{X(W) + 6:.1f}" y="{Z(z) - 4:.1f}" font-size="11">{lab}</text>')
    el.append(f'<text x="{pad}" y="30" font-size="16" font-weight="bold">84 King Street, Paradise Garage: street front, club years (1977-87)</text>')
    legend = " · ".join(f'<tspan fill="{HEX[k] if k != "documented" else "#888"}">■</tspan> {k}' for k in HEX)
    el.append(f'<text x="{pad}" y="{Hpx - 18:.0f}" font-size="12">{legend} · dashed = placeholder size. Sources: NYC tax photos c.1939 and 1980s, Brazee 2016, Bernstein 1979.</text>')
    el.append("</svg>\n")
    (export.OUT_DIR / "facade.svg").write_text("\n".join(el))


def viewer_json():
    """Geometry in metres for the web viewer's street view (viewer/building.json). Standard library only."""
    parts, holes, roof = geometry()
    r = lambda x: round(x * FT, 4)
    mr = DATA["main_room"]
    out = {
        "generated_by": "tools/building.py",
        "frame": "metres; x along King Street (left to right from the street), y up, z out of the front towards the street",
        "lot": {"width": r(v(DATA["lot"]["width"])), "depth": r(v(DATA["lot"]["depth"])), "state": "documented"},
        "wall": r(v(DATA["wall_thickness"])),
        "roof": r(roof),
        "second_floor": r(v(DATA["heights"]["second_floor"])),
        "parts": [{"id": i, "state": st, "kind": k,
                   "pts" if k == "outline" else "box": [[r(x), r(z)] for x, z in d] if k == "outline" else [r(c) for c in d]}
                  for i, st, k, d in parts],
        "openings": [{"id": i, "state": st, "kind": k, "box": [r(c) for c in d]} for i, st, k, d in holes],
        "room": {"centre_x": r(v(mr["centre_x"])), "centre_depth": r(v(mr["centre_y"])), "state": "unknown",
                 "note": mr["note"]},
    }
    (ROOT / "viewer" / "building.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    check_refs()
    viewer_json()
    svg()
    n = cad()
    print(f"wrote facade.svg, building.step and building.glb ({n} parts)")
