# The Saint, 1980: measurement pass

21 December 2026. Draft. Data: `data/venues/saint-1980.json`. Sources: `sources/manifest-saint.json`. Private scans and annotated crops: `sources/_private/saint/` and `sources/_private/saint/measure/` (git-ignored).

This pass measures Charles Terrell's working drawings as they are reproduced on the 1980 opening-season poster. Every copy we hold is a reduction. Only one sheet has dimension strings that can be read (the Second Avenue elevation). All other sizes come from scaling against the 76 ft dome. Nothing here is a survey of the built room.

## Result in one paragraph

The dome is a true hemisphere that springs from the dance floor and spans the old auditorium from side wall to side wall. The room is therefore about 76.5 ft wide inside and about 180 ft long. The dance floor is a platform 21 ft above the lounge floor. The dome centre is 58 ft east of the proscenium wall. No drawing we can read shows a loudspeaker, a bass horn or the amplifier room. The sound system is recorded as two separate sets of figures with no positions.

## Method

1. Each sheet was cropped from the best copy, enlarged, and overlaid with a pixel grid (`measure/grid.py`). Coordinates were read by eye from the grid. Reading error is about 2 px.
2. Copies used:
   - `images/9-…jpg` (800 px): the cross-section. Sharpest copy of that sheet.
   - `images/11-…jpg` (510 x 800): the elevation.
   - `images/saintatlarge-poster-architectural-hires.jpg` (2400 x 1300): all sheets but the bottom row.
   - `images/arkdes-…1000px.jpg`: the bottom row only.
   - The title sequence of the 2020 film pans over the same poster. A 4K frame at t = 8.0 s shows the longitudinal section and the east half of the dance-floor plan about 3.6 times larger than the hires scan. It is soft (probably upscaled) but lines are clean. It is a copy of the poster, so it counts as the same primary source. The 3D model later in the film is not evidence.
3. Scale for each sheet comes from the dome (76 ft), as described below. The elevation uses its own dimension strings.
4. Python was run with `-I`. No new web sources were fetched.

## The scale question

The cross-section is labelled "SECTION - 21'0 WEST OF ℄". Two readings are possible.

| | Adopted | Rejected |
|---|---|---|
| Meaning | The cut is 21 ft west of the dome centre. The arc is a 63.3 ft chord of the 76 ft dome. | The cut is through the dome centre. The arc is the full 76 ft. |
| Cross-section scale | 8.98 px/ft | 7.49 px/ft |
| Room width | 76.3 ft | 91.5 ft |

Checks for the adopted reading:

- Arc width over wall spacing is 569 / 685 = 0.831. A 21 ft offset in a 76 ft sphere gives 0.833.
- On the dance-floor plan the outer circle (516 px) touches both side walls (524 px apart).
- The plan and the longitudinal section are printed at one scale: dome centre to east wall is 625 px on the plan and 638 px on the section, in the same film frame. The section's dome arc is 525 px. That equals the plan's outer circle, not its inner ring (440 px).
- Guard rails in the cross-section come to 3.3 ft.

Checks against it:

- The longitudinal section draws a roof line 58 to 64 ft above the dance floor. The cross-section gives 54.8 ft at the adopted scale and 65.7 ft at the rejected one.
- The low-resolution plan in the bottom row shows a ring 0.83 of the wall spacing. It may be a plan at a higher level, where the dome is narrower.

If the rejected reading were right, every cross-section figure below would be 20 percent larger. One legible dimension string or the tax-lot width would settle this.

## Anchor consistency

- **76 ft by 38 ft: consistent.** The arc at the cut is a semicircle: 284 px high against a half-width of 284.5 px. So the dome is a hemisphere with its equator at dance-floor level. This confirms the shape. It cannot confirm the 76 ft, because 76 ft sets the scale. The longitudinal section gives a height of 35 to 41 ft, depending on which line is the floor.
- **4,800 sq ft: not consistent.** It needs a 78.2 ft circle (5,000 sq ft needs 79.8 ft). The whole footprint under a 76 ft dome is 4,536 sq ft. The flat floor inside the perimeter tiers measures about 65 ft across, about 3,300 sq ft.

## Sheets

| Sheet | What it is | Used |
|---|---|---|
| Cross-section | North-south section, 21 ft west of the dome centre. Roof trusses, old ceiling arch and pilasters, dome arc, two catwalks, platform, ducts, double stair to the lounge, footings. | Yes |
| Longitudinal section | East-west section. Stage house at the west, dome, balcony at the east, raked floor under the platform. | Yes |
| Plan at dance-floor level | Circle with perimeter tiers, a square on the diagonal, stage at the left, rooms at the right. | Yes |
| Elevation | "ELEVATION FACING SECOND AVENUE", with storey heights. | Yes |
| Framing plan | Diagonal grid of members inside a circle that touches two parallel lines 296 px apart. Probably the platform or dome support steel. | Circle-to-wall check only |
| Projector tower | Section of the star machine: sphere on a lattice mast, truss arms for the light rings, mast continues below the floor. Four dimension strings, none legible. | No |
| Plan, bottom row right | 16-sided ring and balcony seating. 1000 px copy only. | No |
| Plan with seating rows and text block | Balcony-level plan. Too faint. | No |
| Six ring plans, ring details, two bottom-left sheets | Light rings and geometry. | No |
| Cutaway poster (separate) | Artist's projection. | Stacking order only |

## Measurement table

Heights are above the dance-floor surface. "±" combines reading error and scale error for the adopted scale. It does not include the 20 percent risk described above.

### Cross-section (`images/9-…jpg`, 8.98 px/ft)

| Value | px | Result | ± | State |
|---|---|---|---|---|
| Dome arc width at the cut | x 111 to 680 | 63.3 ft (the scale) | | inferred |
| Arc apex / computed equator / deck top | y 231 / 515.5 / 512 | springing at 0.0 ft | 0.5 | inferred |
| Inside wall faces | x 60 to 745 | width 76.3 ft | 2 | inferred |
| Pilaster faces | x 100 to 695 | 66.2 ft clear; projection 4.5 ft | 1 | inferred |
| Lounge floor | y 703 | −21.3 ft | 1.5 | inferred |
| Floor around the platform | y 545 | −3.7 ft | 0.5 | inferred |
| Deck depth | y 512 to 530 | 2.0 ft | 0.3 | inferred |
| Dome skirt, top of lighting cove | y 465 | +5.2 ft | 0.7 | inferred |
| Pilaster capital | y 400 | +12.5 ft | 1 | inferred |
| Catwalk floor / top rail | y 300 / 260 | +23.6 / +28.1 ft | 1 | inferred |
| Catwalk inner edges | x 200, 590 | 21.7 ft from the long axis; 30 ft from the dome axis | 1 | inferred |
| Old ceiling crown at the cut | y 222 | +32.3 ft | 1.5 | inferred |
| Truss bearing (wall top) | y 152 | +40.1 ft | 2 | inferred |
| Roof ridge (truss top) | y 20 | +54.8 ft | 5 | inferred |
| Ducts under the platform | x 272, 315, 472, 515; y 569 | 3 ft dia., 6.3 ft below the floor, 8.5 to 13.7 ft either side of the axis | 1 | inferred |
| Ducts at the side walls | x 76, 715; y 569 | 3.6 ft dia., 35.6 ft either side | 1 | inferred |

Labels read on this sheet: LIGHTING COVE, SEATING, RETURN AIR (at the dome base); DOME RETURN, LOUNGE SUPPLY (under the platform); LOUNGE RETURN (at the walls). A DOME SUPPLY label could not be confirmed.

### Longitudinal section (film frame t = 8.0 s, 4K, 6.91 px/ft from the 525 px dome arc)

| Value | px | Result | ± | State |
|---|---|---|---|---|
| Stage rear wall to east wall | x 2460 to 3705 | 180.2 ft | 4 | inferred |
| Stage depth | x 2460 to 2665 | 29.7 ft | 2 | inferred |
| Proscenium to east wall | x 2665 to 3705 | 150.6 ft | 4 | inferred |
| Dome edges | x 2805, 3330 | centre at x 3067.5 | | inferred |
| Dome centre from proscenium | | 58.3 ft | 3 | inferred |
| Dome centre from east wall | | 92.3 ft (plan: 91.5) | 3 | inferred |
| Balcony front from dome centre | x 3350 | 40.9 ft east | 2 | inferred |
| Dome apex above floor line / deck line | y 707; 948 / 990 | 34.9 / 41.0 ft | 3 | inferred |
| Lounge floor below deck line | y 1145 | 22.4 ft | 2 | inferred |
| Roof line above deck line | y 548 | 64.0 ft | 4 | inferred |

The same sheet on the hires poster gives 177 ft for the length (343 px at 1.93 px/ft).

### Dance-floor plan (same film frame, 6.79 px/ft from the 516 px outer circle)

| Value | px | Result | ± | State |
|---|---|---|---|---|
| Centre mark (small square) | (75, 340) | origin | | inferred |
| Outer circle radius | 257 to 260 | 38 ft (the scale) | | inferred |
| North and south walls | y 78, 602 | 77.2 ft apart; circle centred to 1 ft | 2 | inferred |
| Inner ring radius | 220 | flat floor 64.8 ft across | 3 | inferred |
| Perimeter tiers | 220 to 258 | 5.6 ft deep | 1.5 | inferred |
| East wall | x 700 | 92 ft from the centre | 3 | inferred |
| Stair blocks through the tiers | hatched, at NE and SE | on the diagonals | | inferred |

### Elevation (`images/11-…jpg`)

Dimension strings, each marked ±: 1st to 2nd floor **15'-0"**, 2nd to 3rd **10'-6"**, 3rd to 4th **10'-6"**. These three are legible and give 8.83, 9.10 and 8.90 px/ft. The 4th-to-roof and roof-to-gable strings cannot be read; they scale to 9.6 ft and 13.1 ft. Height to the top of the gable 58.7 ft ± 1.5. Width of the front 24.3 ft ± 1 (x 127 to 343).

## Registration

One frame: origin at the dome centre on the dance-floor surface. x = east (toward Second Avenue), y = up, z = south (toward East 6th Street).

- **Theatre footprint:** interior box about 180 ft (x) by 76.5 ft (z). West wall at x = −87.9 ft, proscenium at x = −58.3 ft, east wall at x = +92.3 ft, side walls at z = ±38.2 ft.
- **Cross-section:** the plane x = −21 ft. We do not know which way it looks, so north and south on that sheet cannot be told apart.
- **Longitudinal section:** the plane z = 0 (assumed).
- **Dance-floor plan:** y = 0. West at the left. North at the top is assumed.
- **Booklet lounge plan:** y = −21 ft. Page up is west (BACK BAR on a curve like the stage front), page down is east (ENTRANCE, COAT CHECK). The photo is not rectified: the bar's inner square measures 123, 116, 127 and 118 px on its four sides, so perspective is about 5 percent there. Scale from the thick side walls, 1,155 px apart, taken as the room width: 15 px/ft. Origin tied to the square BAR, taken as the star-machine shaft. With this tie the MEZZ stairs are 29 to 54 ft west of the dome centre, but the cross-section cuts stairs at 21 ft west. The east-west tie is good to about 10 ft only.
- **Orientation** is inferred: the section label says "west of ℄", so the long axis runs east-west; the lobby at 105 Second Avenue leads to the rear of the house, so the balcony end is the east end.
- **Second Avenue:** not tied. No sheet seen shows the lobby building and the auditorium together.

## Sound system

Two configurations. They are not reconciled.

**Early (date not established).** Tim Smith, writing in 2013 (first visit February 1982): 336 speakers in 96 groups; quadraphonic through an Audionics Space and Image Composer; 14 amplifier channels per quadrant; "26,000 watts per channel" (almost certainly the total); 146 dB at the dome centre (a claim); three turntables on a 1,500 lb isolated slab. The earlier project note calls this "the 1980 member pack". None of the saved pack images carries the text, so that is not confirmed.

**1987.** Sound & Communications, October 1987, page images read: 630 speakers in the dome; "four-speaker systems on the floor"; 52 channels in 32 BGW amplifiers (text) but 23 BGW 750B plus 5 BGW 750C in the caption (28); 4 UREI 539 equalisers; 4 Pioneer D-23 crossovers; 32,000 W rms; Eminence, Philips and JBL components; no compression drivers or horns from 100 Hz to 20 kHz; 16 ft exponential folded horns below 100 Hz; quadraphonic; no delays in normal use.

**Positions.** None. Zones recorded without position:

- behind the dome skin, all round the floor (Leslie; the 1987 article);
- "coffin" cabinets 12 to 14 ft long and 2 ft tall, outside the dome (Leslie);
- bass cabinets in the bottom rows of seating (Lederer, of Graebar clubs in general; the drawings do show perimeter seating with return air under it);
- tweeter arrays over the floor (Lederer, general);
- amplifier room in the old organ loft (Leslie);
- speakers on the floor (1987).

Leslie's passage about sub-bass columns in two corners and a corner DJ booth describes 12 West, not the Saint. Do not use it here.

## Zhou model comparison

All 120 one-second frames were viewed (`/private/tmp/claude-501/s/204312490967/scratchpad/saint-frames/`, temporary). The model is a check, not a source.

- **Agrees with the drawings:** triangulated dome on a steel table above the lounge; old pilasters and ceiling arch kept; dark skirt with a glowing cove at the dome base; stairs through portals in the base; central lift with light ring and projector; catwalk and steel outside the dome skin.
- **Not supported by the sheets we can read:** lighting towers on poles inside the perimeter; finishes and furniture.
- **Cannot be compared:** the film gives no way to measure the model, so its wall clearance and floor levels are unknown. The model file would be needed.
- **Silent:** no loudspeaker, bass horn or amplifier room is modelled.

## Contradictions kept

- 336 speakers (Smith) against 630 (1987) against "nearly 500" (NYC LGBT Sites, RBMA).
- 32 BGW amplifiers (1987 text) against 28 (1987 caption).
- 52 channels (1987) against 4 x 14 = 56 (Smith).
- 26,000 W (Smith, RBMA) against 32,000 W rms (1987).
- 4,800 sq ft (most sources) against 5,000 sq ft (Wikipedia) against 4,536 sq ft maximum from the drawings.
- Roof height: 54.8 ft (cross-section) against 58 to 64 ft (longitudinal section).
- Stair position: 21 ft west of centre (cross-section) against 29 to 54 ft (booklet plan as registered).
- The roof steel drawn in the cross-section sits about 1 ft inside the dome arc, so not all of it is in the cut plane.
- The old ceiling crown at the cut (+32.3 ft) is below the dome apex (+38 ft).
- Theatre seats: 2,830 (Cinema Treasures) against 2,654 (Wikipedia).

## Missing

- Every loudspeaker position, the number and place of the bass horns, the DJ booth, the organ loft.
- Any acoustic measurement.
- The dome's perforation pattern and open area.
- Star-machine height and travel; light-ring sizes.
- Balcony levels; lobby position; which way the cross-section looks.
- Tax-lot dimensions.

## Documents that would most reduce uncertainty

1. **A full-resolution copy of the poster or the architectural booklet** (Saint Foundation; Victor Simonelli archive; Stonewall National Museum; NYU Fales MSS.418). One legible dimension string on the cross-section or plan settles the scale question and turns most "inferred" rows into "documented". The booklet also has the second-level and balcony plans.
2. **Peter Spar's sound drawings, or the press that described the system at opening:** After Dark (January and May 1981) and Blueboy, "Power Behind the Dome" (December 1981). These are the only leads for speaker positions and for the source of the 336 figure. Barry Lederer is the contact for Spar's papers.
3. **A building record for the 1926 theatre:** the tax-lot dimensions and the Department of Buildings file, or Xuri Zhou's model file with his sources. Either gives the room width without the dome.

## Validation

`tools/build.py` loads only the Paradise Garage snapshot, so it does not read `saint-1980.json`. The Saint sources are in their own file because `build.py` copies `sources/manifest.json` into `viewer/model.json`; adding to it would make the built viewer model stale. `measure/check_saint.py` runs the unchanged `build.walk` and `build.check_refs` rules over the Saint file: 75 parameters, every non-unknown value has a source and a valid locator.

## Addendum, 21 Dec 2026: lot dimensions resolve the scale ambiguity

NYC MapPLUTO (open data, dataset 64uk-42ks), Manhattan Block 462:
- Lot 35, 223 East 6th Street: the 1996 apartment building on the demolished auditorium site. Lot front **191.17 ft** on East 6th Street, lot depth **90.88 ft**.
- Lot 29, 105 Second Avenue: the front building. 24 ft front, 100 ft deep. This matches the 1926 certificate of occupancy ("24' front").
- Lots 15–17 on East 7th Street have a depth of 90.83 ft, so the block's mid-line falls at about 90.9 ft from 6th Street. The auditorium lot's depth is therefore the full half-block and has not been altered.

What it shows:
- The auditorium's outer north–south dimension cannot exceed about 90.9 ft. **That rules out the alternative reading (cut through the centre, room 91.5 ft wide inside)** and supports the adopted reading: cut 21 ft west of the centre line, room 76.5 ft wide. The remaining ~14 ft would be walls plus side exit passages.
- The adopted 180 ft interior length fits inside the 191 ft lot front.
- Caveat: these are 1996 merged-lot figures. Confirm them against the 1926 tax map, or Lots 31–37 before the merger.
- Evidence state for room width: inferred, now consistent with the lot. It is no longer ambiguous.

## Arrival page and street front, 22 Dec 2026

The Saint now has a scroll-driven arrival page, `viewer/saint.html`. It reads `viewer/saint.json`, which `tools/saint_building.py` makes from `saint-1980.json` and the new `data/venues/saint-building.json`.

- **Front.** Built from Terrell's 1980 elevation at 8.9 px/ft. This is the scale of its three legible storey dimensions, so the storey heights are documented. It shows four storeys under a segmental gable 58.7 ft to the crown, a wide arched entrance with four doors, three tall round-headed bays through floors 2–4, and two pointed niches. **No marquee is drawn.**
- **Site:**
  - Lot 29 is 24 × 100 ft; lot 35 is 191.17 × 90.88 ft (PLUTO).
  - The auditorium is placed behind the Second Avenue lots, with its east wall 100 ft in from the avenue (I).
  - Lot 29 is put 50 ft north of the East 6th Street corner. This is a placeholder (U).
  - The dance floor is put 18 ft above the street. This is also a placeholder (U): its height is on no sheet.
- **Compass.** 223 East 6th Street lies between Second and Third Avenues, so the auditorium runs west from Second Avenue. This agrees with the frame in `saint-1980.json`.
- **Sound.** It is shown only as zones: a band behind the dome skin, four quadrant arcs and a bass ring at the tiers. All are marked unknown, and no cabinet is placed.
- **Next.** There is a lot of published architectural material on the Fillmore East: the 1926 Commodore Theater and the Bill Graham years. It should fix the lobby depth, the auditorium's position, the balcony and the floor levels.
- **Platform and lounge (22 Dec, after Andy's prompt).** The Zhou/Herrera virtual tour (2020) shows the dome raised on a steel platform, with the lounge open beneath it and stepped seating platforms on the lounge floor. That agrees with Terrell's section:
  - lounge floor 21.3 ft below the dance floor;
  - lounge platforms at +2.5 ft and +4.5 ft;
  - a double stair through a mezzanine landing.

  The page now draws the old house floor at lounge level, a deck and steel frame under the dome, the two platforms and the stair. The route goes in at street level through the lounge and up the stair. Column and stair positions are placeholders (U). The red light lines on the frame are scenery after the tour. The tour is a visual reference, not evidence.
- **Projector tower (22 Dec).** Added to the page. Its form comes from Terrell's projector-tower section: a star-machine sphere on a lattice mast, truss arms carrying a ring of lights, and the mast continuing below the floor to a lift. All sizes are placeholders proportioned after the 2020 tour, because the drawing's four dimension strings are illegible: ring about 20 ft across at 16 ft, sphere at about 23 ft. The moving beams are scenery.

## Fillmore East / Commodore research, 22 Dec 2026

A deep research pass ran with Exa and the archives. Full report: `sources/_private/saint/fillmore/FINDINGS.md` (private repo cbdfcde). The headline: Harrison G. Wiseman's 1925 drawings for the Commodore Theater (Job 152), with written dimensions, survive as copies on Keith Mueller's Fillmore East Reconstructed site, along with a 1988 Salvati survey.

**Now in the model:**
- Clear width 77'-9" (D). This supersedes Terrell's 76.5 ft, which was inside its stated ±2 ft.
- Stage 29'-0" (D).
- Proscenium 38'-0" wide (D), with the arch about 36.5 ft high at the springing and 43 ft at the crown (I).
- Cornice +62'-0" above the stage floor (D).
- Roof top 73'-8" above the street (D, 1988).
- Organ lofts beside the proscenium at balcony level (D). This is where the amp room was, according to Leslie.
- The lobby enters the middle of the east wall. That puts lot 29 about 33.4 ft north of East 6th Street (I; it had been a placeholder).
- Dance floor about 8 ft above the street (I). This comes from a visitor's "12 ft above the orchestra floor" plus the 1925 rake. The lounge is then about 13 ft below the street, which fits "set twenty feet into the ground".
- Dome centre about 85 ft east of the stage back wall, from a separate Saint plan (I). This agrees with Terrell's 87.9 ft.

**Speakers (testimony; no coordinates exist):**
- Coffin cabinets 12–14 ft × 2 ft ringing the outside of the dome (Leslie; Metro Guys).
- Bass in the seating ring at the dome base (Metro Guys and Lederer: C).
- Tweeters on the projector structure (Metro Guys and Lederer: C).
- Amps in the organ loft (Leslie plus the 1925 plan: C).

Shown on the page as placed zones and cabinets whose positions are unknown.

**Leads that need a person:**
- NYU University Archives roll "Fillmore East – Plans", drawer RA 5;
- DOB permit NB 54-1925;
- full-resolution scans from Mueller, John Chester or the Saint Foundation;
- *Industrial Design*, January 1981, for the Saint long section.

## Interior rebuilt from Industrial Design, January/February 1981 (23 Dec 2026)

Source: George Finley, "A Star is Born", *Industrial Design*, Jan/Feb 1981, pp. 30-34, scanned in Tim Smith's
Flickr album; with the "Stories of the Saint" architecture film (2010), which shows Terrell's sections and plan.
Private copies and a findings note are in the sources repo (`saint/interior/`).

What changed in the model (`tools/saint_blender.py`, renders in `exports/saint-1980/`, web model `viewer/saint-model.html`):
- **Levels.** The p.34 long section draws one flat lounge floor about 3 ft below the lobby, with the dance floor
  22 ft above it (Terrell 21.3 ft). The dance floor is now ~18 ft above the street (was 8 ft) and the dome's top
  ~56 ft, just under the old ceiling. Inferred from the drawing; consistent with "raised up even with the first balcony".
- **Dome frame.** Meridian ribs and horizontal hoops (four-sided bays), not a geodesic mesh: 1981 photos and the
  dismantling photos. Skin starts 4 ft above the floor at a two-level riser (p.30). Spitz supplied dome and projector (p.32).
- **Platform.** A central steel "tree" of raking struts to the deck, columns to footings, and two big ring ducts under
  the deck (p.31 and p.34 sections; lounge photos). Column count, positions and sizes are inferred.
- **Stairs.** Two long steel-grating ramps join at a grand staircase to the dome level, with ruby neon (p.33, p.34);
  placed in the strip between the dome and the proscenium where the p.34 plan draws switchbacks. Two steel spiral
  stairs at the front end. Run lengths and landing height inferred.
- **Lounge.** Carpeted banquettes, carpet-covered wood cubes (p.34), back bar in the old stage area, coat racks
  between lobby and lounge (p.33). Layout illustrative.
- **Light tower.** Lowest ring 12 ft, projectors 26 ft above the floor at full lift (p.33).
Still open: the structural sheets (column schedule, dome bearing). Leads: Fales MSS.418, the Saint Foundation, DOB 1979-80 alteration file.

### Lounge corrected against the photos (23 Dec 2026)
Compared with the 1981 lounge photos (ID81 p.34; Smith 3346246623, 3347083088) and the 2020 tour, the first rebuild had
too many thin columns, hid the ramps at the stage end and flooded the room red. Now: a few heavy square posts on an
inferred grid; two long steel-grating ramps at mid-height (about 9.5 ft) along both sides with ruby-neon rails, joining at
a landing under the west edge of the deck; the grand staircase climbing to a landing in the strip by the proscenium,
with flights north and south down to the bar floor and up to the two back entrances; stepped carpeted islands and
cubes; dark polished concrete lit by pin spots. All routes, heights and layouts here are inferred from photos.

### Sound system, DJ booth and dance floor added (23 Dec 2026)
From ID81 p.30/p.32/p.34 and testimony, recorded in `data/venues/saint-building.json` (`sound`, `booth`, `dance_floor_finish`):
- 336 speakers in 96 groups, quadraphonic (Audionics Space and Image Composer, 14 amp channels per quadrant), 26,000 W,
  146 dB at the centre and 105 dB at the perimeter.
- 16 sub-bass speakers under the perimeter riser, with 8 strobes (documented count; even spacing inferred).
- High-frequency speakers on formed acrylic sealed 1.25 in. inside the skin, aimed at the dancers (count unknown; 32 groups shown).
- "All of the remaining speakers" on a catwalk outside the dome: the 12-14 ft "coffins" (24 shown, inferred). The catwalk
  now hugs the dome at +23.6 ft instead of floating outside it.
- Tweeters on the tower (testimony).
- DJ booth 20 ft wide and 9 ft high in the riser at the stage end ("control booth is at left inside the dome"; Smith:
  "12 o'clock position"); turntables on a 1,500 lb concrete slab on pneumatic isolators. Depth and fit-out inferred.
- Dance floor: parquet painted black (Leslie, RBMA 2018), shown worn where danced; it moved up to 3/8 in. (ID81).

## Tower, juice bars and balcony (23 Dec)

Checked against the Wikipedia article on the Saint.

- **Light tower.** A circular light tree on a hydraulic lift at the centre of the floor, about 1,500 lights, with a rotating dual-hemisphere Spitz Space System star projector on top. "Ten times brighter" than a planetarium projector is the club's claim. Now in the data file under `light_tower`.
- **Juice bars.** Wikipedia: "a large lounge with several juice bars". Beer on tap was sometimes free, to stay outside State Liquor Authority licensing. The model adds two short counters at the lobby end of the lounge, marked inferred: count and places are not recorded.
- **Balcony.** The kept upper balcony sat above and outside the dome; from it you looked down at the floor through the dome skin. It was the club's dark area and was used for sex, which later made it controversial. The walkthrough has a new stop there.
- **Clashes, resolved in favour of the 1981 article:** 500 speakers (Wikipedia, via a misquote in RBMA 2015) against 336; speakers "attached directly" to the dome against a catwalk outside it; 5,000 sq ft against at most 4,536 sq ft under the dome.
- **Not modelled:** the Black Party and White Party. They are social history; recorded here only.

## Lighting notes, from Tim Smith's photos (23 Dec)

All 82 remaining photos in Tim Smith's Flickr set are now saved in the private repo (`saint/interior/flickr/extra/`), with an index. Flickr gives them no captions; the descriptions are mine. Colour film shifts colour, so these notes give the look, not measured values. The renders follow them.

**Under the dome**
- **The usual state is a deep red-orange wash over the whole skin.** Most of the dance-floor photos show it (e.g. 3346225895, 3346240935, 5534188461, 5534768614).
- **Other states:** pale blue and white with mirror-ball spots (3346243067, 3346244039); magenta and pink (5534768062); white starbursts (3346241333, 3347076502); a planetarium sky of stars on dark red (3347062464, 5534188047).
- **A glowing pink line runs all round the base,** where the riser meets the skin (5534188461, 5534768614).
- **Light banks on poles stand round the rim:** racks of about 12 sealed-beam lamps, tilted up at the dome, like stadium lights (3346241133, 5534188461, 5534768614). At least three show in one frame; the model has eight.
- **Beams:** yellow-white beams sweep up the skin from the banks and the tower (3346241563, 3346241737).
- **The light tower is a wide flat saucer,** about a third of the dome across: radial steel truss on one square column, packed with cans round the rim and on top, the column's base in a clear case (3346240935, 5534768680). The Spitz projector sits on a lattice post above it: a dumbbell of two spheres either side of a frame (5534768614, 5534768680). This replaces the earlier lattice-mast model.
- **The floor reads dark and glossy, picking up the red.**

**The lounge**
- **Dark, warm, low:** steel beams and ducts overhead caught in orange; coloured spots through haze (3346242041).
- **Video:** big screens and small TV monitors hung round the room (5534767954, 5534187741, 5534768152).
- **Pink and blue gobo projections on the walls** (5534767954).
- **Big white flower arrangements** on the bars and tables (5534767954, 5534768152).
- **Steel stairs edged in orange-red neon** (3346246623).

**The back bar** (3347083088, 3347080046, 3347081400)
- **The counter:** a long counter with a lit front edge and a steel top. Its face is grey stone or concrete.
- **Behind the counter:** a back bar of bottles and five registers.
- **The back wall:** a tall silver chain curtain, lit pink, with two big glowing red glass-block panels.
- **Overhead:** a track of spots and a rain of tiny hanging lights.
- **At the ends:** gold starburst arrangements.
- **Lit for work** (3347080046), the bar is white and stainless with square wall sconces. This may be one of the juice bars instead.

**The lobby** (3346240251, 3347076604)
- **The 1926 lobby was kept,** with its gilt coffered ceiling and octagonal centre, marble walls, six bronze doors and brass stanchions. The light is warm and dim.

**Other finds**
- **The DJ booth:** turntables and mixer set against the perforated skin, with a monitor speaker beside them (5534767808, 5534768388).
- **The back stairs:** steel stairs up the outside of the dome to the catwalk (3347076720, 3347076660).
- **The dome being dismantled:** the bare frame of ribs and hoops, the booth and scaffolding (3347082440).
- **A plan sheet:** "Saint Plan 006" (3347114766).

**Placed, not measured:** the saucer's size, the number of light banks, the monitor and gobo positions, and all light intensities.
- **Render rule (23 Dec):** no white or neutral light inside the building, and no tungsten: reds and purples downstairs and in the lobby. Every source is gelled red, amber, magenta, blue, yellow or violet, as in the photos. Mirror-ball spots on the skin and floor. Haze fills the auditorium so beams show. The dome's own glow is kept low, so that the lamps light it. Gel colours and intensities are an impression, not evidence.
