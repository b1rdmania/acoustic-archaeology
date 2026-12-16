#!/usr/bin/env python3
"""Acoustic checks against the 1980 paper. Writes viewer/acoustics.json.

Run: uv run --with numpy python3 tools/acoustics.py

Two experiments, each with a judge outside this code:

1. Treated T60 prediction. Calibrate the area of 1 in, 3 pcf fibreglass so the
   1 kHz T60 lands on the 1 s design target (as the authors did), then predict
   every other band from published absorption data. Judge: the paper reports
   that after the first installation T60 was still too high at 63 and 125 Hz.

2. Sub-bass floor field. Modal sum for a rectangular room, sources at the four
   Levan positions (Fig. 4), damping from the measured 1977 T60. Then reverse
   the polarity of one Levan. Judge: the paper says one reversed horn reduced
   the output of four sub-bass speakers to that of two.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

C = 343.0
FT = 0.3048
SABINE_IMPERIAL = 0.049

# Owens Corning Noise Control Design Guide, Table 20 (ASTM C423).
# 703 plain 1 in: mounting A (on a solid backing) and E-405 (over a 16 in air space).
OC703 = {
    "bands": [125, 250, 500, 1000, 2000, 4000],
    "A": [0.11, 0.28, 0.68, 0.90, 0.93, 0.96],
    "E405": [0.32, 0.32, 0.73, 0.93, 1.01, 1.10],
}
OC703_REF = {
    "title": "Owens Corning, Noise Control Design Guide, Table 20: Fiberglas 700 Series",
    "url": "https://www2.owenscorning.com/quietzonepro/pdfs/NoiseControlDesignGuide.pdf",
    "note": "The paper specifies '1 in thick, 3 lb/cubic ft density fiberglass' but no brand. OC 703 is a 3 pcf 1 in board of the kind; the match is inferred. No data below 125 Hz.",
}


def t60_prediction(venue):
    a = venue["acoustics"]["t60_measured"]
    room = venue["room"]
    V = room["volume"]["value"]
    S = room["surface_area"]["value"]
    bands = a["bands_hz"]
    present = np.array(a["present_sabins_ft2"])
    alpha_mean = present / S  # mean absorption of the empty room's surfaces
    out = {"bands_hz": bands, "measured_empty_s": a["t60_s"], "mountings": {}}
    i1k = bands.index(1000)
    for mount in ("A", "E405"):
        alpha = []
        for f in bands:
            if f in OC703["bands"]:
                alpha.append(OC703[mount][OC703["bands"].index(f)])
            else:
                alpha.append(None)  # 63 Hz: no published value
        # Calibrate area at 1 kHz to hit T60 = 1 s.
        need = SABINE_IMPERIAL * V / 1.0 - present[i1k]
        area = need / (alpha[i1k] - alpha_mean[i1k])
        t = []
        for k, f in enumerate(bands):
            if alpha[k] is None:
                t.append(None)
                continue
            total = present[k] + area * (alpha[k] - alpha_mean[k])
            t.append(round(float(SABINE_IMPERIAL * V / total), 2))
        out["mountings"][mount] = {"area_ft2": int(round(float(area))), "alpha": alpha, "t60_s": t}
    return out


# ---------- modal sub-bass field ----------

def modes(Lx, Ly, Lz, fmax):
    nx = np.arange(int(2 * fmax * Lx / C) + 2)
    ny = np.arange(int(2 * fmax * Ly / C) + 2)
    nz = np.arange(int(2 * fmax * Lz / C) + 2)
    N = np.array(np.meshgrid(nx, ny, nz, indexing="ij")).reshape(3, -1).T
    f = C / 2 * np.sqrt((N[:, 0] / Lx) ** 2 + (N[:, 1] / Ly) ** 2 + (N[:, 2] / Lz) ** 2)
    keep = (f <= fmax) & (f > 0)
    return N[keep], f[keep]


def shape(N, pts, L):
    """Mode shapes at points. pts in room corner frame (0..L)."""
    return np.prod(np.cos(np.pi * N[None, :, :] * pts[:, None, :] / L[None, None, :]), axis=2)


def field(N, fn, eps, V, L, src_pts, src_sign, rcv_pts, f, t60):
    w = 2 * np.pi * f
    wn = 2 * np.pi * fn
    delta = 6.91 / t60
    denom = wn ** 2 - w ** 2 + 2j * delta * w
    ps = shape(N, src_pts, L) * src_sign[:, None]          # (S, M)
    q = (eps / V) * ps.sum(0) / denom                       # (M,)
    return shape(N, rcv_pts, L) @ q                          # (R,)


def sub_field(model, t60_bands, t60_vals, freqs, grid_step=0.5, ear=1.6, src_h=0.55):
    W, H, Lr = model["room"]["box_m"]
    L = np.array([W, H, Lr])
    V = W * H * Lr
    N, fn = modes(W, H, Lr, fmax=max(freqs) * 1.6)
    eps = np.prod(np.where(N == 0, 1.0, 2.0), axis=1)
    lev = [i for i in model["instances"] if i["equipment"] == "levan"]
    src = np.array([[i["position"][0] + W / 2, src_h, i["position"][2] + Lr / 2] for i in lev])
    xs = np.arange(grid_step / 2, W, grid_step)
    zs = np.arange(grid_step / 2, Lr, grid_step)
    X, Z = np.meshgrid(xs, zs)  # rows = z, cols = x
    rcv = np.stack([X.ravel(), np.full(X.size, ear), Z.ravel()], 1)

    def t60_at(f):
        return float(np.interp(np.log(f), np.log(t60_bands), t60_vals))

    cases = {"all": np.ones(len(lev))}
    for k, i in enumerate(lev):
        s = np.ones(len(lev))
        s[k] = -1
        cases[i["id"]] = s
    maps = {c: [] for c in cases}
    mean_db = {c: [] for c in cases}
    for f in freqs:
        t = t60_at(f)
        for c, sign in cases.items():
            p = field(N, fn, eps, V, L, src, sign, rcv, f, t)
            maps[c].append(np.abs(p))
    ref = np.mean([np.mean(m ** 2) for m in maps["all"]])  # one reference for all frequencies
    out_maps = {}
    for c in cases:
        out_maps[c] = []
        for m in maps[c]:
            db = 10 * np.log10(m ** 2 / ref + 1e-12)
            out_maps[c].append([int(round(v * 2)) for v in db.ravel()])  # half-dB steps
            mean_db[c].append(round(float(10 * np.log10(np.mean(m ** 2) / ref)), 2))
    return {
        "grid": {"step_m": grid_step, "nx": len(xs), "nz": len(zs), "ear_height_m": ear,
                 "x0": float(xs[0] - W / 2), "z0": float(zs[0] - Lr / 2)},
        "freqs_hz": freqs,
        "sources": [i["id"] for i in lev],
        "source_height_m": src_h,
        "modes": int(len(fn)),
        "maps_half_db": out_maps,
        "mean_db": mean_db,
    }


def reversal_summary(sf, lo=30, hi=63):
    fr = np.array(sf["freqs_hz"])
    sel = (fr >= lo) & (fr <= hi)
    base = np.array(sf["mean_db"]["all"])[sel]
    res = {}
    for k in sf["sources"]:
        d = np.array(sf["mean_db"][k])[sel] - base
        res[k] = round(float(10 * np.log10(np.mean(10 ** (d / 10)))), 2)
    return {"band_hz": [lo, hi], "level_change_db": res,
            "paper": "Output of four sub-bass speakers 'effectively reduced to that of two' (-6 dB if the four added coherently, -3 dB by power)."}


LAYOUTS = {
    "fig4": {"label": "Fig. 4: one Levan per corner", "src": None},
    "pairs-far": {"label": "Two per far corner", "src": [[0.9, 0.55, 1.02], [2.2, 0.55, 1.02], [17.19, 0.55, 1.17], [15.9, 0.55, 1.17]]},
    "pairs-1.3m": {"label": "Pairs side by side, 1.3 m apart", "src": [[0.9, 0.55, 1.02], [2.2, 0.55, 1.02], [1.07, 0.55, 21.29], [2.37, 0.55, 21.29]]},
}


def layout_test(model, freqs=(25, 28, 31.5, 35, 40, 45, 50, 56, 63)):
    """Reverse one horn in each candidate layout; mean floor level change, empty and treated."""
    W, H, Lr = model["room"]["box_m"]
    L = np.array([W, H, Lr])
    V = W * H * Lr
    N, fn = modes(W, H, Lr, 200)
    eps = np.prod(np.where(N == 0, 1.0, 2.0), axis=1)
    xs = np.arange(0.25, W, 0.5)
    zs = np.arange(0.25, Lr, 0.5)
    X, Z = np.meshgrid(xs, zs)
    rcv = np.stack([X.ravel(), np.full(X.size, 1.6), Z.ravel()], 1)
    lev = [i for i in model["instances"] if i["equipment"] == "levan"]
    out = []
    for key, lay in LAYOUTS.items():
        src = np.array(lay["src"] or [[i["position"][0] + W / 2, 0.55, i["position"][2] + Lr / 2] for i in lev])
        row = {"id": key, "label": lay["label"]}
        for cond, t in (("empty_2.5s", 2.5), ("treated_1s", 1.0)):
            ratios = []
            for f in freqs:
                s = np.ones(len(src))
                p0 = field(N, fn, eps, V, L, src, s, rcv, f, t)
                s[0] = -1
                p1 = field(N, fn, eps, V, L, src, s, rcv, f, t)
                ratios.append(np.mean(abs(p1) ** 2) / np.mean(abs(p0) ** 2))
            row[cond] = round(float(10 * np.log10(np.mean(ratios))), 1)
        out.append(row)
    return {"band_hz": [min(freqs), max(freqs)], "layouts": out,
            "finding": "With the Fig. 4 layout, reversing one Levan raises the mean floor level: the horns are too far apart to cancel. Only paired horns reproduce the paper's 'four reduced to two' (about -3 dB by power). The polarity fault, found about two years after the full install, suggests the Levans then stood in pairs."}


def main():
    data = build.load()
    model = json.loads(build.build(data))
    venue = data["venue"]
    t60 = t60_prediction(venue)
    a = venue["acoustics"]["t60_measured"]
    freqs = [25, 28, 31.5, 35, 40, 45, 50, 56, 63, 71, 80, 90, 100]
    # Low-frequency damping: measured empty-room T60 at 63 Hz, held flat below it (assumption).
    empty = sub_field(model, a["bands_hz"], a["t60_s"], freqs)
    out = {
        "generated_by": "tools/acoustics.py",
        "t60_prediction": t60,
        "absorber_source": OC703_REF,
        "sub_field": {
            "condition": "Empty room, 1 Dec 1977 measured T60 (2.5 s at 63 and 125 Hz, held at 2.5 s below 63 Hz).",
            "method": "Modal sum for a rigid-walled rectangular room with uniform damping from T60. Valid in the modal region (below about 2000*sqrt(T60/V) = 72 Hz here); above that the map is indicative only.",
            "inputs": {
                "room": "documented (Fig. 7)",
                "source_positions": "inferred (Fig. 4, sketch)",
                "source_height": "unknown: 0.55 m placeholder (half the placeholder Levan body)",
                "source_strength": "assumed equal for all four Levans; small horns and other cabinets left out",
                "walls": "assumed rigid; real walls were concrete with openings, skylights and a stage",
            },
            **empty,
        },
        "reversal": None,
    }
    out["reversal"] = reversal_summary(out["sub_field"])
    out["layout_test"] = layout_test(model)
    (ROOT / "viewer" / "acoustics.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print("T60 prediction (treated, s):")
    print("  bands   ", t60["bands_hz"])
    print("  measured", t60["measured_empty_s"])
    for m, v in t60["mountings"].items():
        print(f"  {m:8}", v["t60_s"], f"area {v['area_ft2']} sq ft")
    print(f"modes below {max(freqs)*1.6:.0f} Hz: {out['sub_field']['modes']}")
    print("polarity reversal, mean level change 30-63 Hz:", out["reversal"]["level_change_db"])
    for r in out["layout_test"]["layouts"]:
        print(f"  layout {r['label']:34} empty {r['empty_2.5s']:+} dB  treated {r['treated_1s']:+} dB")
    print("per-frequency mean dB (all in phase):", out["sub_field"]["mean_db"]["all"])
    print("per-frequency mean dB (nw-L reversed):", out["sub_field"]["mean_db"]["nw-L"])


if __name__ == "__main__":
    main()
