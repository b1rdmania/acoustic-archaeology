# Handover: step 2, a listening model of the Paradise Garage

For Codex (Astra). Written 16 December 2026. Read `README.md`, `docs/white-paper.md` and `research-notes/paradise-garage-1980.md` first.

## Start here

- Project folder: `~/Documents/ChatGPT/Acoustic Archeology` (git, `main` tracks `github.com/b1rdmania/acoustic-archaeology`).
- Private files, git-ignored, present only in this folder: `sources/_private/aes1980/` (the 1980 paper scans) and `viewer/_private/fig3.jpg`.
- Serve: `cd viewer && python3 -m http.server 8731`, then open http://127.0.0.1:8731. Public copy: https://b1rdmania.github.io/acoustic-archaeology/
- Check: `python3 tools/build.py --check` and `uv run --with numpy python3 -m unittest discover -s tests -v`.
- First prompt: "Read HANDOVER.md and build step 2, the listening model, on an astra/* branch. Use voicer's room engine and calibrate to the 1977 reverb measurements."

## Where the project is

- Phase A and a minimal Phase B are done. The data in `data/` holds the room, 31 placed marks from Fig. 4, the signal graph and the 1977 reverberation measurement. Every value has an evidence state and a source locator.
- `tools/acoustics.py` checks the model against the paper. It predicts the treated reverberation time (T60) and maps the sub-bass field with a modal sum. Result: the paper's reversed-horn story works only if the Levan horns stood in pairs. See the research notes.
- Viewer: `viewer/` (Three.js r186, static). Serve it with `python3 -m http.server` from `viewer/`.
- Tests: `uv run --with numpy python3 -m unittest discover -s tests -v`. All 35 must pass before you merge.

Research on 16 December added 15 sources (see the research notes). For you, the important ones: the Levan base cabinet is about 54 × 46 in (it matches the Fig. 4 glyphs), the Waldorf used 15 in drivers, and speakers were moved by small amounts on the night. So give the listener the layout as a choice, not as a fact.

## Viewer modes (added 16 December, late)

- **Walk:** first person at 1.6 m. WASD or arrow keys, drag to look. The readout shows the sub-bass level where you stand, for the frequency and reversed horn chosen in the overview.
- **Night:** the room as a line drawing in the cathedral style (`viewer/night.js`, after voicer's `minster/lineart.js`), with bloom. Levans pulse at 120 BPM; this is a picture, not sound.
- **Photo:** a flat measurement drawing over Fig. 3, scaled from the documented 8 ft Levan mouth. The photo loads from `viewer/_private/fig3.jpg`, which is git-ignored. The public site shows the drawing without the photo. Result: the Levan in Fig. 3 has its extension fitted, its main cabinet is about 3.5 ft tall, and the Ultima is at least 49 × 73 in.

Next for photos: full camera matching (solve camera position and lens from known points) needs dated photographs with a visible room. Andy is asking the rights holders. Until he has licences, matched photos stay in `_private/`.

## The task

Make the room audible: a listener chooses a place on the dance floor or near the booth and hears the room's response. Calibrate it to the paper's measurements, not to taste.

1. **Room in the voicer engine.** `~/Documents/voicer` (Andy's Robot Organ web engine; local, not in this repo) already does this for York Minster, St Paul's and St Bartholomew the Great:
   - `engine/minster.js`, `engine/stbarts.js`: rooms as plans of cells, with octave-band materials and a `CALIB` array.
   - `engine/acoustics.js`: stochastic ray tracing in six octave bands (125 Hz to 4 kHz), air absorption, specular plus diffuse reflection; `decay()` measures the result.
   - `engine/auralize.js`: two-ear impulse response (spherical head, not a measured HRTF).
   - `engine/trace-worker.js`, `engine/rooms.js`: worker entry and room registry.
   - `minster/lineart.js`, `minster/scene-stbarts.js`: the cathedral line drawings. Use this line-art style for the Garage pictures.
   Add a `garage` room the same way. The box is 17.98 × 25.66 × 5.03 m (59 × 84.2 × 16.5 ft, Fig. 7). Take positions from `viewer/model.json`; do not re-digitise Fig. 4.
2. **Calibrate against 1977.** For the empty room, set the concrete absorption so the traced T30 matches the measured T60 per band: 2.5, 3.0, 3.2, 3.4, 3.0, 2.2 s at 125 Hz to 4 kHz. Report the error per band. This is the judge: a fitted room that cannot hit these numbers is wrong.
3. **Treated room.** Add 1 in, 3 pcf fibreglass (Owens Corning 703 data is in `tools/acoustics.py`) on the high side walls and as V panels. Check against the paper: 1 s within 5% from 250 Hz to 2 kHz and within 25% from 125 Hz to 8 kHz at the third session. Ray tracing should agree with the Sabine prediction in `acoustics.py`. If it does not, explain why.
4. **Below 125 Hz, use the modal model.** Ray tracing is not valid in the sub-bass. Use `sub_field()` in `tools/acoustics.py` (validated: lowest mode = c/2L, Weyl count within 10%, reciprocity) and join it to the traced response at about 100 Hz.
5. **Sources.** Feed each speaker group with its crossover band from `data/signal/paradise-garage-1980.json` (4-way, 18 dB/octave Butterworth). Directivity is unknown, so use omnidirectional sources and label them as such.
6. **Demo.** Let the listener reverse one Levan. Show it for the paired layout and for the Fig. 4 layout, because they give opposite results.
7. **Music.** Use only audio that is licensed or provided by the user. Do not ship copyrighted recordings.

## Rules

- Every input carries its evidence state. A guess is a labelled placeholder, never a value with no state.
- No claim of authentic reproduction. The paper's own words: 'This is an empty room T60 and would of course be lower with a crowded dance floor.' Crowd absorption is unknown. Give it as a parameter with a range.
- The scans in `sources/_private/` are git-ignored. Never commit them. Cite and link the paper.
- Work on `astra/*` branches. Open a pull request into `main`. Andy merges after he has listened.
- Keep `tools/build.py --check` and the tests green. Add tests for each calibration claim.

## Out of scope

The Saint. Physical builds. A measured HRTF. Crowd modelling beyond one absorption parameter.
