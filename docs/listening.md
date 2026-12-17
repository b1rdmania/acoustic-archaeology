# Listening to the Paradise Garage

Start [in the booth](http://127.0.0.1:8731/#booth). Play the original King Street loop at low volume or use Load audio for a local recording. Files are decoded on device. Stereo preserves the original channels. Light room, the listening default, adds a quiet room return to the stereo record (gain 0.025, 230 Hz high-pass, Q about 0.71). Raw model uses only the convolved mono send with a fixed −20 dB playback trim. The trim preserves relative differences between listening positions. Output dynamics protect against peaks.

Switch mixes at the same playhead position. Solo, polarity and DJ boost controls select Raw model so that the direct recording cannot mask the comparison. The light blend is a listening choice separate from the calibration. Click the decks, tilt the panel, follow the Bozak routes or change the two house boosts. Switch to Night to see the four input bands light the room. Meters show approximate passband energy with separate display scales, not measured SPL.

Select a cabinet to inspect its signal path, position, modelled travel time and left-ear response. Solo keeps the playhead running. The response plot samples the unboosted cabinet impulse at 161 log frequencies relative to its strongest sampled bin. Very narrow peaks may fall between samples. The Room menu changes the listener independently of the camera. Walk snapshot samples the current Walk position and heading when chosen. Room changes retrace in a worker. The previous trace plays until the replacement arrives.

## What can be placed

[Fierstein and Long, AES preprint 1694 (1980)](https://www.acoustilog.com/disco1.html) describes the balcony and planned double rack on p. 2. Fig. 5 shows the rack and open-reel machine. Fig. 9 and p. 5 establish the tilting control panel. Page 4 describes elastic turntable isolation at about 2 Hz. The block diagram shows three decks, Bozak, tape and microphone inputs, loops, monitoring and amplifier groups. Page 3 documents up to 16 dB on the outer crossover bands.

[Danny Krivit's recollection](https://djhistory.com/read/danny-krivit-rolled-through-disco/) supports an elevated sightline, a large social space and a sliding light board. Fig. 4 omits the booth. Its placement opposite the stage, elevation, work surface, equipment order, monitor shapes, panel travel, knob layout, finishes and platter speed are illustrative. The data keeps all spatial values unknown with explicit placeholders. No later mixer or exact turntable model is attributed to the 1980 system. Rack slots do not identify individual amps. The deck, mixer, EQ, monitor and effects routes are inspectable. Only the house crossover, boosts, polarity and propagation are audible. The booth receiver hears the house without a separate monitor feed.

## Calibration

Run `node tools/calibrate.mjs --fit` to refine effective surface losses by inverse decay rate and `node tools/calibrate.mjs` to check the stored fit. Run `node --test tests/listening.test.mjs` with Node 22.12+ for regression checks. The test uses 6,000 rays, a 1 m receiver, 2 ms bins, 4 s trace, a corner-frame source at (2, 3, 1) m and receiver at the centre, 1.6 m high. Seed 17 fits and seed 91 checks the same geometry. The fit is to the empty room on 1 December 1977 (Figs. 6–7). Errors are traced T30 extrapolated to 60 dB minus published T60, in seconds.

| Hz | Empty measured | Empty trace | Error | 1 in trace | Sabine A / E405 | Within later tolerance |
|---:|---:|---:|---:|---:|---:|:---|
| 125 | 2.5 | 2.483 | −0.017 | 2.035 | 2.50 / 1.74 | No |
| 250 | 3.0 | 2.992 | −0.008 | 2.015 | 2.02 / 1.91 | No |
| 500 | 3.2 | 3.193 | −0.007 | 1.123 | 1.21 / 1.18 | No |
| 1000 | 3.4 | 3.389 | −0.011 | 1.019 | 1.00 / 1.00 | Yes |
| 2000 | 3.0 | 2.992 | −0.008 | 1.005 | 0.95 / 0.91 | Yes |
| 4000 | 2.2 | 2.175 | −0.025 | 0.939 | 0.85 / 0.79 | Yes |
| 8000 | 1.4 | 1.409 | +0.009 | 0.751 | unavailable | Borderline estimate |

The authors report 1 s ±5% from 250–2000 Hz and ±25% at the outer bands by session three. The one-inch model tests an earlier treatment. The authors subsequently thickened wall absorption. The 250 and 500 Hz misses remain unresolved. No third-session coefficients were fitted.

The inferred [703 material](https://www2.owenscorning.com/quietzonepro/pdfs/NoiseControlDesignGuide.pdf) comes from tools/acoustics.py. Use the mean of its two area estimates. The upper two metres of the long walls use mounting A. The remaining area represents the V panels in Fig. 8 as an equivalent ceiling fraction using E405 capped at unity. The split and coverage are assumptions. Sabine assumes diffuse mixing. Rays can miss the high walls and travel parallel to the ceiling, while covering the ceiling also changes repeated vertical reflections. Mounting, saturation, air loss and finite sampling also differ. The 8 kHz extension holds 4 kHz board coefficients and assumes 0.10 dB/m air loss. Its apparent pass is within simulation uncertainty.

## Audio assumptions

- Adapted voicer engine/acoustics.js and auralize.js at 309e926 into a standalone rectangular Garage cell. Playback uses 450 rays per feed, 35% scatter, a direct spherical head path and randomised band noise per ear. The head radius, air, scattering, head shadow and 25 cm minimum direct distance are modelling defaults. No measured HRTF, speaker polar patterns, cabinet responses or historical gain calibration are available.
- Below the crossover, engine/modal.js implements the damped oscillator equivalent of tools/acoustics.py sub_field, through 160 Hz. A fourth-order Linkwitz–Riley split blends pressure responses at 100 Hz. The rigid-box approximation becomes uncertain above roughly 72 Hz in the empty room. Sub decay is held at the 125 Hz fit. The modal level uses a fixed 100 Hz reference bandwidth. Relative bass balance remains an assumption. Crowd adds 0–0.5 equivalent floor absorption as distributed loss, with the same Sabine increment for modal damping.
- Placement follows Fig. 4 counts even where the diagram differs. The paired alternative uses the existing 1.3 m hypothesis. The overview map remains the separate empty Fig. 4 experiment. Source height is 0.55 m for Levans, the hang elevation for arrays, half the drawn height for other bass and 85% for the inferred Ultima mid feed. Baffle circles show driver scale schematically, including otherwise hidden drivers. Horn paths remain unknown.
- Use both printed band overlaps, equal source strength and third-order Butterworth edges. Unplaced transducers are omitted. The player limits output peaks. Numerical calibration tests room energy before crossover, convolution and output dynamics. Listening comparisons do not establish historical authenticity.

[Listen](http://127.0.0.1:8731/#listen) hides the inspector. The needles indicate output RMS in dBFS after dynamics processing. The dotted floor is an artistic visualisation of the horn feeds, separate from the computed modal map. Use Explore or Escape to return.

On loopback only, the player checks for an optional title in `viewer/_private/default.txt` and its recording in `viewer/_private/default.mp3`. Both files are ignored by Git. Serve the local viewer with `python3 -m http.server 8731 --bind 127.0.0.1 --directory viewer`. Publish only tracked files.
