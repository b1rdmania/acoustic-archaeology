#!/usr/bin/env python3
"""Write viewer/saint.json: the Saint's street front, site and dome room in metres, for saint.html.

Usage: python3 tools/saint_building.py [--check]

Reads data/venues/saint-1980.json (room, from Terrell's drawings) and
data/venues/saint-building.json (front and site). Standard library only.
Every number keeps its evidence state; placeholders say so.

Viewer frame (metres): x along Second Avenue, 0 at the East 6th Street building line,
+ north; y up from the street; z east, 0 at the Second Avenue building line, so the
block runs into -z.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FT = 0.3048
ROOM = json.loads((ROOT / "data/venues/saint-1980.json").read_text())
SITE = json.loads((ROOT / "data/venues/saint-building.json").read_text())
OUT = ROOT / "viewer" / "saint.json"


def v(p):
    return p["value"]


def st(p):
    return p.get("state", "unknown")


def m(ft):
    return round(ft * FT, 4)


def build():
    b, r, lv = ROOM["building"], ROOM["room"], ROOM["levels"]
    f, s = SITE["front"], SITE["site"]

    along0 = v(s["front_lot_along"])
    east_wall = v(s["auditorium_east_wall_depth"])
    side0 = v(s["auditorium_side_wall_from_6th"])
    shell = SITE["shell_1925"]
    width = v(shell["clear_width"])          # documented 1925 width supersedes Terrell's 76.5 ft (inside its +/-2 ft)
    length = v(b["interior_length"])
    stage_y = -v(shell["stage_floor_below_street"])
    dance = v(s["dance_floor_above_street"])
    centre_from_east = v(r["dome_centre_from_east_wall"])

    front = {
        "x0": m(along0), "width": m(v(f["width"])), "state": st(f["width"]),
        "levels": [m(z) for z in v(f["levels"])], "levels_state": st(f["levels"]),
        "gable_crown": m(v(f["gable_crown"])), "gable_state": st(f["gable_crown"]),
        "entry": {k: m(f["entry_arch"][k]) for k in ("x0", "x1", "spring", "crown")} | {"doors": f["entry_arch"]["doors"], "state": f["entry_arch"]["state"]},
        "bays": [[m(a), m(c)] for a, c in f["window_bays"]["x"]], "bay_z": [m(f["window_bays"]["z0"]), m(f["window_bays"]["z1"])],
        "bay_state": f["window_bays"]["state"],
        "niches": [[m(a), m(c)] for a, c in f["niches"]["x"]], "niche_z": [m(f["niches"]["z0"]), m(f["niches"]["z1"])],
        "lot_depth": m(s["front_lot"]["depth"]), "roof": m(v(f["levels"])[4]),
        "position_state": st(s["front_lot_along"]),
    }
    hall = {
        "x0": m(side0), "x1": m(side0 + width), "z_east": m(-east_wall), "z_west": m(-east_wall - length),
        "state": st(b["interior_width"]), "position_state": st(s["auditorium_east_wall_depth"]),
        "floor_y": m(dance + v(lv["lounge_floor"])),
        "bearing_y": m(stage_y + v(shell["cornice"])), "bearing_state": st(shell["cornice"]),
        "ridge_y": m(v(shell["roof_top_above_street"])), "height_state": st(shell["roof_top_above_street"]),
        "stage_y": m(stage_y), "stage_state": st(shell["stage_floor_below_street"]),
        "proscenium": {"width": m(v(shell["proscenium_width"])), "spring": m(stage_y + v(shell["proscenium_spring"])),
                       "crown": m(stage_y + v(shell["proscenium_crown"])), "state": st(shell["proscenium_width"]),
                       "height_state": st(shell["proscenium_crown"])},
        "organ_loft_y": m(stage_y + 18.0), "organ_loft_state": st(shell["organ_lofts"]),
        "lot": {"x0": 0, "x1": m(s["auditorium_lot"]["depth"]), "z_east": m(-east_wall), "z_west": m(-east_wall - s["auditorium_lot"]["front_on_6th"])},
    }
    cz = -east_wall - centre_from_east
    dome = {
        "cx": m(side0 + width / 2), "cz": m(cz), "y": m(dance), "y_state": st(s["dance_floor_above_street"]),
        "radius": m(v(r["dome_diameter"]) / 2), "state": st(r["dome_diameter"]),
        "skirt": m(v(r["dome_skirt_height"])), "flat_radius": m(v(r["dance_floor_flat_diameter"]) / 2),
        "tiers_state": "inferred",
        "surround_y": m(dance + v(lv["surrounding_floor"])),
        "lounge_y": m(dance + v(lv["lounge_floor"])), "lounge_state": st(lv["lounge_floor"]),
        "catwalk_y": m(dance + v(lv["catwalk_floor"])),
        "proscenium_z": m(cz - v(r["dome_centre_from_proscenium"])),
        "balcony_front_z": m(cz + 41.0), "balcony_state": "inferred",
    }
    snd = SITE["sound"]
    sound = {
        "coffins": {"length": m(13.0), "height": m(2.0), "state": "unknown", "form_state": st(snd["coffins"])},
        "bass_state": st(snd["bass"]), "tweeter_state": st(snd["tweeters"]), "amp_room_state": st(snd["amp_room"]),
        "early": {k: ROOM["sound_systems"]["early"][k]["value"] for k in ("speakers", "groups")},
        "y1987": {"speakers_in_dome": ROOM["sound_systems"]["y1987"]["speakers_in_dome"]["value"],
                  "bass_horn_length_m": m(ROOM["sound_systems"]["y1987"]["bass_horn_length"]["value"])},
        "zones": [z["zone"] for z in ROOM["sound_systems"]["zones_without_position"]],
        "positions": "unknown",
    }
    return {
        "generated_by": "tools/saint_building.py",
        "frame": "metres; x along Second Avenue (+ north, 0 at East 6th Street), y up from the street, z east (0 at the Second Avenue building line)",
        "front": front, "hall": hall, "dome": dome, "sound": sound,
        "notes": {
            "placeholders": [k for k, p in s.items() if isinstance(p, dict) and p.get("placeholder")],
        },
    }


def main():
    text = json.dumps(build(), separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit("viewer/saint.json is stale: run python3 tools/saint_building.py")
        print("ok: viewer/saint.json current")
        return
    OUT.write_text(text)
    print("wrote viewer/saint.json")


if __name__ == "__main__":
    main()
