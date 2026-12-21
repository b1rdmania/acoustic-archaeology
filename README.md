# Acoustic Archaeology

Evidence-led models of lost dance floors and their sound systems. First snapshot: Paradise Garage, main dance floor, as published by Fierstein and Long at the AES 67th Convention, October 1980 (preprint 1694).

Live viewer: https://b1rdmania.github.io/acoustic-archaeology/

Handover for the listening model: `HANDOVER.md`. White paper: `docs/white-paper.md`.

## Run

```sh
python3 tools/build.py                      # validate data, write viewer/model.json
uv run --with numpy python3 tools/acoustics.py   # acoustic checks, writes viewer/acoustics.json
uv run --with numpy python3 -m unittest discover -s tests -v   # 42 tests (6 need numpy)
python3 tools/export.py --pdf               # drawings (DXF, SVG, PDF), 3D DXF, acoustic model (OBJ), 1:100 print (STL)
uv run --python 3.12 --with cadquery python3 tools/export_step.py   # STEP solids + glTF
cd viewer && python3 -m http.server 8731    # open http://127.0.0.1:8731
```

`python3 tools/export.py --check` fails if `exports/` is stale. See `exports/paradise-garage-1980/README.md`.

`python3 tools/build.py --check` fails if the data is invalid or `model.json` is stale. `build.py` uses only the Python standard library; `acoustics.py` needs numpy. Three.js r186 is vendored in `viewer/vendor/` (same version as glow-robots).

## Layout

| Path | Contents |
|---|---|
| `sources/manifest.json` | Source registry: locators (page, figure), review status, rights. |
| `sources/_private/` | Local scans for research. Git-ignored. Do not publish. |
| `data/equipment.json` | Cabinet types and their parameters. |
| `data/venues/paradise-garage-1980.json` | Room, plan calibration, placed marks, acoustics, open questions. |
| `data/signal/paradise-garage-1980.json` | Signal graph from the block diagram. |
| `tools/build.py` | Validator and model builder. |
| `tools/export.py` | Plan and section drawings (DXF R12, SVG, PDF), acoustic model (OBJ + per-band absorption), 1:100 print model (STL). Standard library only. |
| `tools/export_step.py` | STEP assembly of solids and glTF, from the same model. Needs CadQuery. |
| `exports/` | Generated files from `tools/export.py`. Do not edit by hand. |
| `tools/acoustics.py` | Treated-T60 prediction and modal sub-bass field, checked against the paper. Needs numpy. |
| `tests/` | Provenance, units, room arithmetic, plan, signal graph, reproducibility. |
| `viewer/` | Static Three.js viewer. |
| `research-notes/` | What is verified, approximate and missing. |

## Data rules

Every parameter has a `state`: `documented`, `corroborated`, `inferred` or `unknown`.

- A value that is not `unknown` must have at least one `refs` entry. The entry must name a source in the manifest and a locator that the source has.
- An `unknown` value is `null`. It can have a `placeholder`, which the viewer draws as a dashed outline.
- Numeric values carry a unit. The build adds the SI value.
- Positions come from Fig. 4 pixel coordinates and the plan calibration, never typed in metres.

The build refuses data that breaks these rules.

## Frame

Origin at the room centre, floor level. x = plan right, y = up, z = toward the stage. Metres. Compass bearing unknown.
