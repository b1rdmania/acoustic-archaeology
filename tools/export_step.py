#!/usr/bin/env python3
"""Export the venue model as a STEP assembly of solids (Fusion 360, SolidWorks, FreeCAD, Onshape).

Usage: uv run --python 3.12 --with cadquery python3 tools/export_step.py

Needs CadQuery, so it sits outside the standard-library exports and is not
compared by export.py --check. Geometry comes from the same validated model.

Coordinates: metres, Z up (CAD convention). X = model x, Y = -model z, Z = model y.
Each part is named <id> and coloured by its evidence state. The room is a single
interior-volume solid: wall and slab thicknesses are not documented, so none are drawn.
"""
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export  # noqa: E402

RGB = {"documented": (0.92, 0.92, 0.89), "corroborated": (0.62, 0.72, 0.86),
       "inferred": (0.88, 0.54, 0.29), "unknown": (0.48, 0.48, 0.48)}


def prism(xz, y0, y1):
    pts = [(x, -z) for x, z in xz]
    return cq.Workplane("XY").workplane(offset=y0).polyline(pts).close().extrude(y1 - y0)


def main():
    m = export.model()
    W, H, L = m["room"]["box_m"]
    hgt, hst = export.stage_height(m)
    asm = cq.Assembly(name=m["snapshot"]["id"])

    room = cq.Workplane("XY").box(W, L, H, centered=(True, True, False))
    rs = m["room"]["height"]["state"]
    asm.add(room, name=f"room_interior-{rs}", color=cq.Color(*RGB[rs], 0.15))

    for feat in m["features"]:
        asm.add(prism(feat["outline_m"], 0.0, hgt), name=f"{feat['id']}-height_{hst}",
                color=cq.Color(*RGB[hst], 0.6))

    for inst in m["instances"]:
        y0, y1 = export.y_range(inst)
        asm.add(prism(export.footprint(inst), y0, y1), name=f"{inst['id']}-{inst['equipment']}-{inst['state']}",
                color=cq.Color(*RGB[inst["state"]], 1.0))

    out = export.OUT_DIR / "model.step"
    asm.export(str(out))
    asm.export(str(export.OUT_DIR / "model.glb"))
    print(f"wrote {out.relative_to(export.ROOT)} and model.glb: {len(m['instances']) + 1 + len(m['features'])} solids")


if __name__ == "__main__":
    main()
