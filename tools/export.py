#!/usr/bin/env python3
"""Export the venue model as drawings, an acoustic model and a print model.

Usage: python3 tools/export.py [--check] [--pdf]
  --check  regenerate in memory and compare with exports/; write nothing.
  --pdf    also print drawings.pdf with headless Chrome (not compared by --check).

Everything is derived from the validated model that tools/build.py builds, so
the exports cannot drift from the data. Standard library only.

Outputs (exports/<snapshot>/):
  plan.dxf, plan.svg        plan, layers by evidence state
  section.dxf, section.svg  long and cross sections, all objects projected
  model3d.dxf               3D CAD model (3DFACE, Z up), layers by part and evidence state\n  room.obj, room.mtl        acoustic model: inward-facing room surfaces + objects
  acoustics.json            per-band absorption for the room surfaces
  print-1to100.stl          1:100 print model in mm (open top; no hung arrays or unknown marks)
"""
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = build.ROOT
FT = build.FT
STATES = build.STATES
OUT_DIR = ROOT / "exports" / build.SNAPSHOT

# DXF colour numbers (ACI) and SVG colours per evidence state
ACI = {"documented": 7, "corroborated": 5, "inferred": 30, "unknown": 8, "frame": 7, "note": 7}
INK = {"documented": "#1a1a1a", "corroborated": "#2f5fa7", "inferred": "#c8641e",
       "unknown": "#8a8a8a", "frame": "#1a1a1a", "note": "#1a1a1a"}
DASHED = {"unknown"}


def model():
    return json.loads(build.build(build.load()))


def f(x):
    """Fixed-precision number for deterministic text output."""
    s = f"{x:.4f}"
    return "0.0000" if s == "-0.0000" else s


def ft_in(m):
    total = m / FT * 12
    feet, inches = divmod(round(total, 1), 12)
    return f"{int(feet)}'-{inches:g}\""


# ---------- shared geometry ----------

def footprint(inst):
    """Plan corners (x, z) of an instance, rotated as the viewer rotates it."""
    x0, _, z0 = inst["position"]
    w, _, d = inst["size"]
    r = math.radians(inst.get("rot_deg", 0))
    c, s = math.cos(r), math.sin(r)
    pts = []
    for dx, dz in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)):
        pts.append((x0 + dx * c - dz * s, z0 + dx * s + dz * c))
    return pts


def hung(inst):
    return inst["equipment"] == "tweeter-array"


def y_range(inst):
    """Vertical extent: standing objects start at y (floor or the cabinet below); hung objects are centred on y."""
    y = inst["position"][1]
    h = inst["size"][1]
    return (y - h / 2, y + h / 2) if hung(inst) else (y, y + h)


def stage_height(m):
    feat = m["features"][0]
    return feat["height"]["si"]["value"], feat["height"]["state"]


# ---------- 2D drawing ops ----------

class Sheet:
    def __init__(self):
        self.ops = []  # (kind, layer, data)

    def line(self, a, b, layer):
        self.ops.append(("line", layer, (a, b)))

    def poly(self, pts, layer, closed=True):
        n = len(pts)
        for i in range(n if closed else n - 1):
            self.line(pts[i], pts[(i + 1) % n], layer)

    def circle(self, c, r, layer):
        self.ops.append(("circle", layer, (c, r)))

    def text(self, p, s, h, layer="note", anchor="start"):
        self.ops.append(("text", layer, (p, s, h, anchor)))

    def bounds(self):
        xs, ys = [], []
        for kind, _, d in self.ops:
            if kind == "line":
                for p in d:
                    xs.append(p[0]); ys.append(p[1])
            elif kind == "circle":
                (cx, cy), r = d
                xs += [cx - r, cx + r]; ys += [cy - r, cy + r]
            else:
                (px, py), s, h, _ = d
                xs += [px, px + len(s) * h * 0.6]; ys += [py, py + h]
        return min(xs), min(ys), max(xs), max(ys)


def to_dxf(sheet):
    layers = sorted({op[1] for op in sheet.ops})
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC",
           "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LTYPE", "70", "2",
           "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid", "72", "65", "73", "0", "40", "0.0",
           "0", "LTYPE", "2", "DASHED", "70", "0", "3", "Dashed", "72", "65", "73", "2", "40", "0.3",
           "49", "0.2", "49", "-0.1",
           "0", "ENDTAB", "0", "TABLE", "2", "LAYER", "70", str(len(layers))]
    for lay in layers:
        out += ["0", "LAYER", "2", lay.upper(), "70", "0", "62", str(ACI[lay]),
                "6", "DASHED" if lay in DASHED else "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for kind, lay, d in sheet.ops:
        L = lay.upper()
        if kind == "line":
            (x1, y1), (x2, y2) = d
            out += ["0", "LINE", "8", L, "10", f(x1), "20", f(y1), "30", "0.0",
                    "11", f(x2), "21", f(y2), "31", "0.0"]
        elif kind == "circle":
            (cx, cy), r = d
            out += ["0", "CIRCLE", "8", L, "10", f(cx), "20", f(cy), "30", "0.0", "40", f(r)]
        else:
            (px, py), s, h, anchor = d
            out += ["0", "TEXT", "8", L, "10", f(px), "20", f(py), "30", "0.0", "40", f(h), "1", s]
            if anchor == "middle":
                out += ["72", "1", "11", f(px), "21", f(py), "31", "0.0"]
    out += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def to_svg(sheet, title):
    x0, y0, x1, y1 = sheet.bounds()
    pad = 1.0
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    w, h = x1 - x0, y1 - y0
    tx = lambda x: f(x - x0)
    ty = lambda y: f(y1 - y)  # SVG y runs down
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(w)} {f(h)}" '
           f'width="{f(w * 10)}mm" height="{f(h * 10)}mm" font-family="Helvetica, Arial, sans-serif">',
           f"<title>{esc(title)}</title>", '<rect width="100%" height="100%" fill="#ffffff"/>']
    for kind, lay, d in sheet.ops:
        col = INK[lay]
        dash = ' stroke-dasharray="0.25 0.15"' if lay in DASHED else ""
        if kind == "line":
            (a, b) = d
            out.append(f'<line x1="{tx(a[0])}" y1="{ty(a[1])}" x2="{tx(b[0])}" y2="{ty(b[1])}" '
                       f'stroke="{col}" stroke-width="0.05"{dash}/>')
        elif kind == "circle":
            (cx, cy), r = d
            out.append(f'<circle cx="{tx(cx)}" cy="{ty(cy)}" r="{f(r)}" fill="none" '
                       f'stroke="{col}" stroke-width="0.05"{dash}/>')
        else:
            (px, py), s, hh, anchor = d
            out.append(f'<text x="{tx(px)}" y="{ty(py)}" font-size="{f(hh * 1.35)}" fill="{col}" '
                       f'text-anchor="{anchor}">{esc(s)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def wrap(s, n=100):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


def legend(sh, x, y, m, extra):
    snap = m["snapshot"]
    lines = [(f"{snap['venue']}: {snap['space']}", 0.7, "note")] + extra
    lines += [(t, 0.35, "note") for t in wrap(f"Configuration: {snap['configuration']}")]
    lines += [
        (f"Date range {snap['date_range']['from']} to {snap['date_range']['to']}. Source: Fierstein & Long, AES preprint 1694 (1980).", 0.35, "note"),
        ("Units: metres. Origin: room centre at floor level. Compass bearing unknown.", 0.35, "note"),
        ("Evidence state (layer):", 0.35, "note"),
        ("documented: printed in a primary source", 0.35, "documented"),
        ("corroborated: two independent sources agree", 0.35, "corroborated"),
        ("inferred: derived from sources (e.g. Fig. 4 sketch positions)", 0.35, "inferred"),
        ("unknown: placeholder only, dashed", 0.35, "unknown"),
        ("Generated by tools/export.py from data/ via tools/build.py. Do not edit by hand.", 0.3, "note"),
    ]
    prev = None
    for s, h, lay in lines:
        if prev is not None:
            y -= (prev + h) * 0.9
        sh.text((x, y), s, h, lay)
        prev = h


# ---------- plan ----------

def plan_sheet(m):
    W, H, L = m["room"]["box_m"]
    room = m["room"]
    room_state = build.STATES[max(STATES.index(room["width"]["state"]), STATES.index(room["length"]["state"]))]
    P = lambda x, z: (x, -z)  # plan: z toward the stage is drawn downward
    sh = Sheet()
    sh.poly([P(-W / 2, -L / 2), P(W / 2, -L / 2), P(W / 2, L / 2), P(-W / 2, L / 2)], room_state)

    for feat in m["features"]:
        sh.poly([P(x, z) for x, z in feat["outline_m"]], feat["state"])
        cx = sum(p[0] for p in feat["outline_m"]) / len(feat["outline_m"])
        cz = sum(p[1] for p in feat["outline_m"]) / len(feat["outline_m"])
        hgt, hst = stage_height(m)
        sh.text(P(cx, cz), feat["name"].upper(), 0.5, feat["state"], "middle")
        sh.text(P(cx, cz + 0.9), f"height unknown (placeholder {hgt:.1f} m)", 0.25, hst, "middle")

    for inst in m["instances"]:
        st = inst["state"]
        if hung(inst):
            x, _, z = inst["position"]
            sh.circle(P(x, z), inst["size"][0] / 2, st)
            sh.text(P(x + 0.4, z), f"{inst['id']} (hung)", 0.25, st)
        else:
            sh.poly([P(x, z) for x, z in footprint(inst)], st)
            x, _, z = inst["position"]
            sh.text(P(x, z), inst["id"], 0.22, st, "middle")

    # dimensions
    off = 1.2
    # x span is the data's "length" (59 ft); z span is its "width" (84.2 ft)
    sh.line(P(-W / 2, -L / 2 - off), P(W / 2, -L / 2 - off), room["length"]["state"])
    sh.text(P(0, -L / 2 - off - 0.25), f"{ft_in(W)} ({W:.2f} m), {room['length']['state']}", 0.35,
            room["length"]["state"], "middle")
    sh.line(P(-W / 2 - off, -L / 2), P(-W / 2 - off, L / 2), room["width"]["state"])
    sh.text(P(-W / 2 - off - 0.3, 0), f"{ft_in(L)} ({L:.2f} m)", 0.35, room["width"]["state"], "start")
    sh.text(P(-W / 2 - off - 0.3, 0.6), room["width"]["state"], 0.3, room["width"]["state"], "start")

    n_inf = sum(1 for i in m["instances"] if i["state"] == "inferred")
    legend(sh, W / 2 + 2.0, L / 2, m, [
        (f"PLAN. Room {ft_in(W)} x {ft_in(L)}, height {ft_in(H)} (AES Fig. 7).", 0.45, "note"),
        (f"{len(m['instances'])} placed marks from Fig. 4 ({n_inf} inferred). Fig. 4 is a sketch, not to scale.", 0.35, "note"),
    ] + [(t, 0.3, "note") for t in wrap("Not drawn (positions unknown): " + "; ".join(n["item"] for n in m["not_modelled"][:3]) + ".", 110)])
    return sh


# ---------- sections ----------

def section_sheet(m):
    W, H, L = m["room"]["box_m"]
    room = m["room"]
    sh = Sheet()
    hgt, hst = stage_height(m)

    def one(axis, ox, title):
        # axis "z": long section, horizontal = z (stage to the right); axis "x": cross section
        span = L if axis == "z" else W
        S = lambda u, y: (ox + u, y)
        sh.poly([S(-span / 2, 0), S(span / 2, 0), S(span / 2, H), S(-span / 2, H)], room["height"]["state"])
        sh.text(S(0, H + 0.5), title, 0.45, "note", "middle")
        sh.text(S(span / 2 + 0.3, H / 2), f"{ft_in(H)} ({H:.2f} m) {room['height']['state']}", 0.3,
                room["height"]["state"])
        for feat in m["features"]:
            us = [p[1] if axis == "z" else p[0] for p in feat["outline_m"]]
            sh.poly([S(min(us), 0), S(max(us), 0), S(max(us), hgt), S(min(us), hgt)], hst)
        for inst in m["instances"]:
            pts = footprint(inst)
            us = [p[1] if axis == "z" else p[0] for p in pts]
            y0, y1 = y_range(inst)
            st = inst["state"]
            sh.poly([S(min(us), y0), S(max(us), y0), S(max(us), y1), S(min(us), y1)], st)
            if hung(inst):
                u = inst["position"][2] if axis == "z" else inst["position"][0]
                sh.line(S(u, y1), S(u, H), "unknown")

    one("z", 0.0, "LONG SECTION (all objects projected; stage to the right)")
    one("x", L / 2 + W / 2 + 4.0, "CROSS SECTION (all objects projected)")
    legend(sh, -L / 2, -1.5, m, [
        ("SECTIONS. Elevations: cabinets stand on the floor, corner Ultimas on their Levans (Fig. 3); tweeter arrays hung at the documented height.", 0.4, "note"),
        ("Stage height is unknown; the dashed outline is a placeholder.", 0.35, "note"),
    ])
    return sh


# ---------- acoustic model (OBJ) ----------

def box_faces(xz, y0, y1):
    """Quads of a prism over a convex plan polygon, outward normals (CCW seen from outside)."""
    n = len(xz)
    bottom = [(x, y0, z) for x, z in xz]
    top = [(x, y1, z) for x, z in xz]
    # plan polygon orientation: make it CCW when seen from above (+y), i.e. in (x, -z)
    area = sum(xz[i][0] * -xz[(i + 1) % n][1] - xz[(i + 1) % n][0] * -xz[i][1] for i in range(n))
    if area < 0:
        bottom, top = bottom[::-1], top[::-1]
    faces = [top, bottom[::-1]]
    for i in range(n):
        j = (i + 1) % n
        faces.append([bottom[i], bottom[j], top[j], top[i]])
    return faces


def room_faces(W, H, L, inward=True):
    x0, x1, z0, z1 = -W / 2, W / 2, -L / 2, L / 2
    v = {
        "floor": [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)],
        "ceiling": [(x0, H, z0), (x0, H, z1), (x1, H, z1), (x1, H, z0)],
        "wall_far": [(x0, 0, z0), (x0, H, z0), (x1, H, z0), (x1, 0, z0)],     # z = -L/2 (winding fixed below)
        "wall_stage": [(x0, 0, z1), (x1, 0, z1), (x1, H, z1), (x0, H, z1)],   # z = +L/2
        "wall_left": [(x0, 0, z0), (x0, 0, z1), (x0, H, z1), (x0, H, z0)],    # x = -W/2
        "wall_right": [(x1, 0, z0), (x1, H, z0), (x1, H, z1), (x1, 0, z1)],   # x = +W/2
    }
    centre = (0.0, H / 2, 0.0)

    def faces_in(q):
        a, b, c = q[0], q[1], q[2]
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        mid = [sum(p[i] for p in q) / 4 for i in range(3)]
        return sum(n[i] * (centre[i] - mid[i]) for i in range(3)) > 0

    out = {}
    for k, q in v.items():
        q = q if faces_in(q) else q[::-1]
        out[k] = q if inward else q[::-1]
    return out


def obj_text(m):
    W, H, L = m["room"]["box_m"]
    hgt, hst = stage_height(m)
    verts, lines = [], [f"# {m['snapshot']['venue']}: acoustic model, metres, y up. Generated by tools/export.py.",
                        "# Room surfaces face inward. Absorption per band: acoustics.json.", "mtllib room.mtl"]

    def emit(group, mtl, faces):
        lines.append(f"g {group}")
        lines.append(f"usemtl {mtl}")
        for face in faces:
            idx = []
            for p in face:
                verts.append(p)
                idx.append(str(len(verts)))
            lines.append("f " + " ".join(idx))

    for name, quad in room_faces(W, H, L).items():
        emit(f"room_{name}", "room_surface", [quad])
    for feat in m["features"]:
        emit(f"{feat['id']}_placeholder", "stage_unknown_height", box_faces(feat["outline_m"], 0.0, hgt))
    for inst in m["instances"]:
        y0, y1 = y_range(inst)
        emit(f"src_{inst['id']}", f"{inst['equipment']}_{inst['state']}", box_faces(footprint(inst), y0, y1))
    vtext = [f"v {f(x)} {f(y)} {f(z)}" for x, y, z in verts]
    return "\n".join(lines[:3] + vtext + lines[3:]) + "\n"


def mtl_text(m):
    hexrgb = lambda h: " ".join(f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
    names = {("room_surface", "documented"), ("stage_unknown_height", "unknown")}
    names |= {(f"{i['equipment']}_{i['state']}", i["state"]) for i in m["instances"]}
    out = ["# Display colours by evidence state. Acoustic data: acoustics.json."]
    for name, st in sorted(names):
        out += [f"newmtl {name}", f"Kd {hexrgb(INK[st])}", ""]
    return "\n".join(out)


def acoustics_json(m):
    W, H, L = m["room"]["box_m"]
    t = m["acoustics"]["t60_measured"]
    s_ft2 = m["room"]["surface_area"]["value"]
    v_ft3 = m["room"]["volume"]["value"]
    bands = []
    for hz, t60, a in zip(t["bands_hz"], t["t60_s"], t["present_sabins_ft2"]):
        bands.append({"hz": hz, "t60_s": t60, "absorption_sabins_ft2": a,
                      "absorption_m2": round(a * FT ** 2, 3),
                      "mean_alpha": round(a / s_ft2, 4)})
    hgt, _ = stage_height(m)
    return json.dumps({
        "generated_by": "tools/export.py",
        "condition": t["condition"], "date": t["date"], "state": t["state"], "refs": t["refs"],
        "room_box_m": [round(W, 4), round(H, 4), round(L, 4)],
        "volume_ft3": v_ft3, "surface_area_ft2": s_ft2,
        "bands": bands,
        "how_to_use": ("Assign mean_alpha per band to every room_* group in room.obj. It reproduces the measured "
                       "empty-room T60 by Sabine's formula (0.049 V / A, imperial). It is a room average, not a "
                       "per-surface value: the paper gives no surface breakdown."),
        "treatment": {"total_added_sabins_ft2": 3000, "state": "documented",
                      "positions": "unknown", "refs": m["acoustics"]["treatment"]["refs"],
                      "note": "About 3,000 sabins of broadband absorption were added for a 1 s target T60. "
                              "Panel positions are not given, so the model carries no treatment geometry."},
        "t60_target_s": m["acoustics"]["t60_target"]["value"],
        "objects": "src_* groups are the placed cabinets (positions inferred from Fig. 4). "
                   f"stage_placeholder uses a {hgt} m placeholder height (unknown).",
    }, indent=1, ensure_ascii=False) + "\n"


# ---------- 3D CAD (DXF 3DFACE) ----------

def dxf3d_text(m):
    """3D DXF (R12 3DFACE), metres, Z up (CAD convention): X = x, Y = -z, Z = y.
    Layers are <PART>-<STATE>, coloured by evidence state."""
    W, H, L = m["room"]["box_m"]
    hgt, hst = stage_height(m)
    room_state = m["room"]["height"]["state"]
    parts = []  # (layer, state, faces)
    for name, quad in room_faces(W, H, L).items():
        parts.append((f"ROOM_{name.upper()}-{room_state.upper()}", room_state, [quad]))
    for feat in m["features"]:
        parts.append((f"STAGE-{hst.upper()}", hst, box_faces(feat["outline_m"], 0.0, hgt)))
    for inst in m["instances"]:
        y0, y1 = y_range(inst)
        st = inst["state"]
        parts.append((f"{inst['equipment'].upper()}-{st.upper()}", st, box_faces(footprint(inst), y0, y1)))
    layers = sorted({(lay, st) for lay, st, _ in parts})
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC",
           "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(layers))]
    for lay, st in layers:
        out += ["0", "LAYER", "2", lay, "70", "0", "62", str(ACI[st]), "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    C = lambda p: (p[0], -p[2], p[1])
    for lay, _, faces in parts:
        for face in faces:
            quads = [face] if len(face) <= 4 else [[face[0], face[i], face[i + 1]] for i in range(1, len(face) - 1)]
            for q in quads:
                q = [C(p) for p in q]
                if len(q) == 3:
                    q = q + [q[2]]
                out += ["0", "3DFACE", "8", lay]
                for k, (x, y, z) in enumerate(q):
                    out += [str(10 + k), f(x), str(20 + k), f(y), str(30 + k), f(z)]
    out += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"


# ---------- print model (STL) ----------

def tri(face):
    return [(face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1)]


def stl_bytes(m, scale=10.0, wall_mm=2.0):
    """1:100 model in mm (1 m -> 10 mm). Floor slab and walls outside the room; open top."""
    W, H, L = m["room"]["box_m"]
    hgt, _ = stage_height(m)
    t = wall_mm / scale  # wall thickness in model metres
    solids = []
    x0, x1, z0, z1 = -W / 2, W / 2, -L / 2, L / 2
    rect = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
    solids.append(box_faces(rect(x0 - t, x1 + t, z0 - t, z1 + t), -t, 0.0))          # floor slab
    solids.append(box_faces(rect(x0 - t, x0, z0 - t, z1 + t), 0.0, H))                # left wall
    solids.append(box_faces(rect(x1, x1 + t, z0 - t, z1 + t), 0.0, H))                # right wall
    solids.append(box_faces(rect(x0, x1, z0 - t, z0), 0.0, H))                        # far wall
    solids.append(box_faces(rect(x0, x1, z1, z1 + t), 0.0, H))                        # stage wall
    for feat in m["features"]:
        solids.append(box_faces(feat["outline_m"], 0.0, hgt))
    role = {e["id"]: e.get("role") for e in m["equipment"]}
    for inst in m["instances"]:
        if hung(inst) or role[inst["equipment"]] == "unknown":
            continue  # hung arrays would float; marks of unknown purpose would print as solid fact
        y0, y1 = y_range(inst)
        solids.append(box_faces(footprint(inst), y0, y1))
    tris = []
    for faces in solids:
        for face in faces:
            tris += tri(face)
    head = b"Acoustic Archaeology 1:100 mm, generated by tools/export.py".ljust(80, b" ")
    out = [head, struct.pack("<I", len(tris))]
    for a, b, c in tris:
        P = lambda p: (round(p[0] * scale, 4), round(-p[2] * scale, 4), round(p[1] * scale, 4))  # z-up for printers
        A, B, C = P(a), P(b), P(c)
        u = [B[i] - A[i] for i in range(3)]
        v = [C[i] - A[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        ln = math.sqrt(sum(k * k for k in n)) or 1.0
        out.append(struct.pack("<12fH", *(k / ln for k in n), *A, *B, *C, 0))
    return b"".join(out)


# ---------- readme ----------

def readme(m):
    W, H, L = m["room"]["box_m"]
    return f"""# Exports: {m['snapshot']['venue']} ({build.SNAPSHOT})

Generated by `python3 tools/export.py` from the validated data. Do not edit by hand; edit `data/` and regenerate.
`python3 tools/export.py --check` fails if these files are stale. `--pdf` also prints `drawings.pdf` (needs Chrome).

| File | Use |
|---|---|
| `plan.dxf`, `plan.svg` | Plan. Opens in any CAD program (DXF R12, metres). Layers = evidence states. |
| `section.dxf`, `section.svg` | Long and cross sections, all objects projected. |
| `model3d.dxf` | 3D CAD model (DXF R12 3DFACE, metres, Z up). Opens in 3D in AutoCAD, Rhino, SketchUp, FreeCAD. Layers `<PART>-<STATE>`. |\n| `model.step`, `model.glb` | Solid-body CAD assembly (STEP AP214; Fusion 360, SolidWorks, FreeCAD, Onshape) and a glTF copy. Made by `tools/export_step.py` (needs CadQuery). Named parts, coloured by evidence state. The room is one interior-volume solid: wall thicknesses are not documented. |\n| `building.step`, `building.glb`, `facade.svg` | The whole building at 84 King Street: the street front in detail (seven bays, windows, doors, parapet), the rest of the lot as a massing box, and the main room on the second floor at a placeholder position. Made by `tools/building.py` (needs CadQuery) from `data/venues/paradise-garage-building.json`. `facade.svg` is the street elevation coloured by evidence state. Not compared by `--check`. |
| `drawings.pdf` | Plan and sections for print or letters (when generated with `--pdf`). |
| `room.obj`, `room.mtl` | Acoustic model, metres, y up. Room surfaces face inward; groups `room_*`, `stage_placeholder`, `src_<id>`. |
| `acoustics.json` | Per-band absorption that reproduces the measured empty-room T60 (1 Dec 1977). |
| `print-1to100.stl` | 1:100 print model in mm, z up: {W*10:.0f} x {L*10:.0f} mm, walls {H*10:.0f} mm high, open top. Leaves out the hung tweeter arrays and the marks of unknown purpose (unlabelled cells). Cabinets with unknown heights print at their placeholder heights. |

Room box: {W:.3f} x {H:.3f} x {L:.3f} m (59 x 16.5 x 84.2 ft, AES Fig. 7, documented).
Cabinet positions are inferred from Fig. 4, a sketch not drawn to scale. The stage height is unknown (placeholder).
Treatment panels, the DJ booth and the amplifier racks are not modelled: their positions are not documented.
"""


# ---------- main ----------

def render(m):
    plan, section = plan_sheet(m), section_sheet(m)
    venue = m["snapshot"]["venue"]
    return {
        "plan.dxf": to_dxf(plan), "plan.svg": to_svg(plan, f"{venue}: plan"),
        "section.dxf": to_dxf(section), "section.svg": to_svg(section, f"{venue}: sections"),
        "model3d.dxf": dxf3d_text(m),
        "room.obj": obj_text(m), "room.mtl": mtl_text(m), "acoustics.json": acoustics_json(m),
        "print-1to100.stl": stl_bytes(m), "README.md": readme(m),
    }


def print_pdf(out_dir):
    chrome = shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not Path(chrome).exists():
        print("Chrome not found: drawings.pdf not written", file=sys.stderr)
        return
    html = ("<!doctype html><meta charset=utf-8><style>@page{size:A3 landscape;margin:12mm}"
            "body{margin:0}img{width:100%;height:auto;max-height:270mm;object-fit:contain;display:block;"
            "page-break-after:always}</style>"
            f'<img src="{(out_dir / "plan.svg").as_uri()}"><img src="{(out_dir / "section.svg").as_uri()}">')
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "drawings.html"
        page.write_text(html)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", f"--print-to-pdf={out_dir / 'drawings.pdf'}",
                        page.as_uri()], check=True, capture_output=True, timeout=120)
    print(f"wrote {(out_dir / 'drawings.pdf').relative_to(ROOT)}")


def main():
    files = render(model())
    if "--check" in sys.argv:
        stale = []
        for name, data in files.items():
            p = OUT_DIR / name
            want = data.encode() if isinstance(data, str) else data
            if not p.exists() or p.read_bytes() != want:
                stale.append(name)
        if stale:
            print("exports are stale: run python3 tools/export.py (" + ", ".join(stale) + ")", file=sys.stderr)
            sys.exit(1)
        print("ok: exports current")
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (OUT_DIR / name).write_bytes(data.encode() if isinstance(data, str) else data)
    print(f"wrote {len(files)} files to {OUT_DIR.relative_to(ROOT)}")
    if "--pdf" in sys.argv:
        print_pdf(OUT_DIR)


if __name__ == "__main__":
    main()
