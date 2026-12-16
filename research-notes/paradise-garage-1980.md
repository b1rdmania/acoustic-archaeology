# Paradise Garage, 1980: status after Phase A and minimal Phase B

16 December 2026.

## Primary source

Fierstein, A. and Long, R., *State-of-the-Art Discotheque Sound Systems: System Design and Acoustical Measurement*. AES 67th Convention, New York, 31 Oct to 3 Nov 1980, preprint 1694 (AES E-Library 3682). Read in full from the ten scan images on acoustilog.com. The white paper's reference [5] is correct.

The most useful item was not in the white paper: the Fig. 7 printout records the room as **59 × 84.2 × 16.5 ft** (81,968.7 cu ft). That gives a documented scale for the dance floor. 59 × 84.2 = 4,968 sq ft, which agrees with the "5,000 square foot dance floor" in the text.

## Verified (documented)

- Room box 59 × 84.2 × 16.5 ft. Volume and surface area in the printout agree with the box (tests).
- Empty-room T60 on 1 Dec 1977: 2.5 / 2.5 / 3.0 / 3.2 / 3.4 / 3.0 / 2.2 / 1.4 s, 63 Hz to 8 kHz. All Sabine values in the printout agree with 0.049 V / T (tests).
- Target T60 of 1 s, reached at the third session: ±5% from 250 Hz to 2 kHz, ±25% from 125 Hz to 8 kHz (authors' report).
- Treatment: about 3,000 sabins; 1 in, 3 lb/cu ft fibreglass; V panels on 1,000+ hooks.
- Levan horn: W-type hyperbolic folded horn, 2 × 18 in 500 W drivers, extension mouth 8 × 3.5 ft (28 sq ft), claimed to 30 Hz.
- Waldorf: rear-loaded hyperbolic horn, after the Jensen Imperial; JBL horn lens on top; 800 Hz crossover.
- Ultima: three stackable sections, tri-amplified.
- Tweeter arrays: 4 JBL tweeters at 90°, about 9 ft above the floor, six arrays.
- Crossover: 4-way, 18 dB/oct Butterworth, 20 Hz subsonic. DJ has up to 16 dB on the sub and top bands.
- Signal graph from the block diagram (sources, Bozak mixer, effects loops, crossover, dbx Boom Box, amplifier groups).

## Approximate (inferred)

- Positions of all 31 marks. Fig. 4 is a sketch, not to scale (aspect 1.34 against 1.43). Each axis is scaled separately to the room. Error is up to about 3% of the room.
- Orientation: the 84.2 ft walls are the plan's left and right walls (text puts Waldorfs on the "longer sides").
- Footprints are the glyph sizes on the sketch. Some far-corner glyphs reach past the wall line when drawn at that size.
- Stage outline.

## Missing (unknown)

- Every cabinet height and depth, and every internal horn path. Drawn as dashed placeholders.
- Stage height, booth position and height, amp rack position, panel and skylight positions, compass bearing.

## Contradictions kept as found

- Ultima: 4 in the text, 4 bass sections in the block diagram, 6 U cells in Fig. 4.
- Small sub-bass: 4 in the text and block diagram, 3 SB marks in Fig. 4.
- Klipsch: 4 in the block diagram, 2 K marks in Fig. 4.
- Levan size: 8 ft mouth against a ~4 ft glyph and a near-square face in Fig. 3.
- Stacking: Fig. 3 shows Ultima on Levan; Fig. 4 shows them side by side.
- Crossover "main bass 20 to 800 Hz" overlaps the 20–100 Hz sub band.
- Fig. 4 is the layout designed before the move, not a survey of the built room.

## Transcription note

The 4 kHz "sabins to be added" value has a broken last digit in the scan. It is read as 2190.8 because 4016.47 − 1825.67 = 2190.80. The first draft read 2190.5; the Sabine test found the error.

## Not read in this pass

NYC LGBTQ Historic Sites, NYU Disco Archive, In Sheep's Clothing, Papenburg 2016 (one footnote only). The white paper's dates for opening, closing and demolition are not checked here.

## Acoustic checks against the paper (tools/acoustics.py)

The paper contains its own test data. Two experiments use it as the judge.

**1. Treated reverb.** The 1 in fibreglass area is sized so 1 kHz reaches the 1 s target, as the authors did (about 3,300 to 3,500 sq ft). Each other band is then predicted from Owens Corning 703 data, a 3 pcf, 1 in board that matches the paper's spec (brand inferred). Prediction: 125 Hz stays at 1.7 to 2.5 s and 250 Hz at about 2 s. Paper: T60 was still too high at 63 and 125 Hz after the first installation, and the wall absorption was made thicker. The prediction agrees at 125 Hz. It also predicts a 250 Hz excess that the paper does not mention.

**2. The reversed horn.** Modal sum for the rectangular room, with the four Levans at their Fig. 4 positions and damping from the measured 1977 T60. The paper says one reversed horn cut the output of four sub-bass speakers to that of two. In the model:

| Levan layout | Mean floor change, 25 to 63 Hz, empty / treated |
|---|---|
| Fig. 4, one per corner | +4.0 / +1.3 dB |
| Two per far corner | −0.5 / −1.8 dB |
| Pairs side by side, 1.3 m | −2.0 / −2.8 dB |

With one horn per corner, the horns are too far apart (18 to 25 m; 8.6 m wavelength at 40 Hz) for the reversal to cancel. It only moves peaks and nulls (−25 dB at the floor centre at 63 Hz). The paper's result appears only when the reversed horn stood beside another. **Finding: when the impulse test was done, about two years after the full install, the Levans were probably paired, not one per corner as drawn in Fig. 4.** This agrees with the block diagram, which drives the Levans in pairs, and with Fig. 3. This is a model result, not a fact. Dated photographs can confirm it (question q-levan-pairing).

Model checks: lowest axial mode equals c/2L, mode count within 10% of Weyl's formula, source/receiver reciprocity to 1e-9. Limits: rigid walls, equal source strengths, source height a placeholder (0.55 m), small horns and other cabinets left out, valid below about 72 Hz.

## Further research, 16 December

15 more sources are now in `sources/manifest.json`, each marked "read" or "search result only". The ones that change the model:

- **Plan scale has an outside check.** Scott Fitlin (Audio Heritage, 2006) gives the Levan's base W bin as "about 54'' w x 46'' d", rising to 8 ft wide with the extension. Fig. 4's L glyph, scaled to the Fig. 7 room, is 1.30 × 1.13 m against 1.37 × 1.17 m. Fig. 4 draws the cabinets near scale and the Levans without the extension. A test now holds this to 10%.
- **Waldorf drivers:** "RLA did use 15" drivers in his Waldorf" (Audio Heritage, 2011). Forum statement; inferred.
- **Dates:** construction parties from 1977, official opening 28 January 1978, closed 26 September 1987, demolished 2018 (NYC LGBTQ Historic Sites; Lawrence 2003). Richard Long died in 1986 (9 December per Disco-Disco).
- **Early phase:** the small room was the disco and the future main room the lounge (Krivit 1998). The opening night in the main room failed, and the parties moved back to the small room until "more speakers were built and the room got treated" (DePino, in Lawrence 2003).
- **Booth:** "right above the dancefloor" (Krivit). Elevation still unknown.
- **Layout was not fixed.** Staff recall moving speakers "an inch" on the night (Time Out 2018).
- **Contradictions kept:** total floor 20,000 sq ft (paper) against 10,000 sq ft (NYC LGBTQ Sites). "V-shaped panels" (paper) against "upside-down fiberglass pyramids" (Fierstein, in Lawrence 2016).
- **Levan pairing:** no source either way. Next evidence is dated photographs: Bill Bernstein 1979, an unattributed dance-floor view from 1981, Paul McKee 1986, and the Fales MSS.483 booth negatives (by appointment).
- **Second lead for drawings:** Kenny Powers took over RLA and reportedly holds Long's drawings and schematics (Disco-Disco; unverified).
- **System fate:** moved to the Paradise Ballroom, W. 43rd St., then auctioned (Disco-Disco; one source).

Not used as evidence: In Sheep's Clothing's equipment list (no sources), the claim that the subs were designed for the film *Earthquake* (NPR, folklore), and forum talk of "double Berthas".

## Fig. 3 measured (16 December, late)

Fig. 3 shows the Levan with its extension fitted: flared side panels, and a front face of width:height 2.2 to 2.4 against 2.29 for the documented 8 × 3.5 ft mouth. With the mouth as the scale (84.7 px/m on the crop), measured flat and front-on:

- Levan main cabinet: about 3.5 ft tall (the Ultima stands on the same top line as the mouth).
- Ultima: 49 in wide and 73 in to the frame top (83 in with the cap). These are lower bounds because the Ultima stands behind the mouth plane: up to about +15%.
- Ultima frame: four bays and a cap around a centre column of four round elements. The text says three sections.

The camera cannot be solved from Fig. 3 alone: the paper's crop hides the photo's centre. A full camera match needs an uncropped, dated photo of the room.

## Next steps (proposed, not started)

1. Acoustilog says it holds the full RLA crossover schematics, and Kenny Powers reportedly holds Long's drawings. Ask Fierstein for those and for any cabinet drawings or dimensions. This one request could change the most `unknown` rows.
2. Find dated photographs (NYU collection) to test Fig. 4 against the built room: corner stacking, the X marks, the blank cells.
3. Fix the room in the building: King Street side, entrance ramp, booth.
4. Model one Levan exterior from a drawing or a surviving cabinet. Model the internals only with a source.
5. Export glTF from the same data when an external tool needs it. The viewer builds the geometry from `model.json` at load time.
6. The Saint and any acoustic simulation wait for review.
