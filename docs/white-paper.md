# Acoustic Archaeology
## Reconstructing lost spaces and the sound systems that defined them

**Daneel — concept white paper and engineering handover**  
**16 December 2026 · v0.1 · Research proposal**

## Abstract

When a historically important nightclub closes, much more than its building is lost. Its spatial arrangement, sound system, lighting, engineering decisions and the experiences of its community can disappear together. Photographs and recordings preserve fragments, but rarely explain how the elements worked as a whole.

Acoustic Archaeology proposes a new digital collection of historically grounded, explorable architectural and electroacoustic reconstructions. The first two subjects are New York's Paradise Garage and The Saint: clubs whose sound systems were integral to both their design and cultural significance.

The initial objective is not to reproduce the exact sound of an analogue system through digital playback. It is to preserve and explain the architecture of sound: the rooms, cabinets, drivers, electronics, materials, placement and engineering principles that made these environments distinctive. Acoustic simulation is an optional second layer, used to investigate their behaviour rather than claim a definitive recreation of the listening experience.

## 1. The proposition

**Preserve the places, systems and engineering knowledge through which music was experienced.**

Robot Organ reconstructs an instrument in software. Acoustic Archaeology extends that approach to the room and its sound system as a single instrument-like environment. Its core is an evidence-led digital model, not a fictional nightclub or a generic audio effect.

The proposal sits at the intersection of architectural conservation, sound-system culture, industrial design, dance music history and acoustic heritage. Archaeoacoustics and acoustic digital twins are already established areas of research; applying their methods to modern nightclub heritage is the opportunity here. [1][2]

The distinction matters. An attractive 3D rendering may be wrong. A convincing digital audio effect may also be wrong. Every reconstruction must make its evidence and uncertainty visible.

### Intended audience

- Analogue hi-fi enthusiasts, loudspeaker builders and sound-system engineers.
- DJs, producers, record collectors and dance music historians.
- Architects, acoustic researchers, designers and students.
- Former patrons, LGBTQ+ heritage organisations and cultural archives.

## 2. First subjects

### 2.1 Paradise Garage — 84 King Street, New York

Paradise Garage developed out of construction-era parties in 1977, formally opened in 1978 and closed in 1987. The former garage building was demolished in 2018. Its principal dance floor is commonly described as approximately 5,000 square feet (465 m²). Resident DJ Larry Levan collaborated closely with the sound-system designers. [3][4]

The system designed by Richard Long, with acoustic engineering by Alan Fierstein, is an especially strong starting point because the team published a contemporary engineering paper in 1980. The paper's speaker plan identifies distributed Ultima full-range cabinets, Waldorf bass speakers, Levan sub-bass horns, additional horn cabinets and overhead tweeter arrays. Fierstein's firm also reports retaining the original RLA crossover schematics. [5][6]

**Research priority:** reconstruct the 1980 documented dance-floor configuration before attempting later configurations or the entire building. The system evolved; photographs from different years cannot automatically be treated as contemporaneous.

Initial objects:

- Dance floor and stage; booth location and elevation where supported by evidence.
- Speaker stacks, locations, orientations and overhead arrays.
- Levan horn exterior and its internal acoustic path, subject to reliable dimensions.
- Waldorf, Ultima and other documented cabinets.
- Mixer, crossover, amplification and delay stages as a signal-flow diagram.
- Entrance ramp, lounge and other spaces in a later release, following verification of their dimensions and relationships.

The 1980 technical paper, archival photographs and surviving equipment documentation are the foundation. Their relationship to any particular historical configuration must be established before combining them. [4–7]

### 2.2 The Saint — 105 Second Avenue, New York

The Saint operated from 1980 to 1988 in the former Fillmore East. The club's architectural designer Charles Terrell placed an elevated circular dance floor beneath a perforated aluminium dome approximately 76 feet (23.2 m) across and 38 feet (11.6 m) high. The dome concealed an extensive loudspeaker installation and supported an elaborate planetarium lighting experience. [8][9]

A contemporary 1987 technical account describes a four-channel sound system, 630 speakers, 52 channels of amplification across 32 BGW amplifiers, and custom 16-foot folded exponential bass horns. The article distinguishes between the low-frequency horns and the driver system above 100 Hz. Other historical accounts describe roughly 500 speakers and 630 drivers; these numbers may reflect different counting conventions or configurations and must not be silently reconciled. [9][10]

**Research priority:** reconstruct the dome, dance floor, surrounding levels and documented speaker zones; establish the original architectural plans and the state of the installation being represented.

Initial objects:

- Dome and perforated surface; visible and concealed structural elements.
- Circular dance floor, balconies and surrounding rooms.
- Distributed speaker zones and bass horn locations, where documented.
- Four-channel signal topology, amplification and loudspeaker groups.
- Central star-projector and lighting apparatus, following architectural evidence.

Period drawings, a surviving architectural booklet and a substantial NYU collection establish a credible research route. Coverage and access to complete plans remain to be confirmed. [8][11][12][13]

### Why these two?

The clubs show contrasting approaches to creating an immersive dance-floor sound field: distributed horn-loaded stacks and dedicated acoustic treatment at Paradise Garage, versus the large concealed distributed system and dome at The Saint. Studying both makes the platform more valuable than a one-off recreation.

Both were also important queer cultural spaces; the Garage was particularly significant to Black and Latino queer communities. Their engineering cannot be separated from the people and social conditions that made the rooms meaningful. [3][8]

## 3. The analogue question

The original systems used physical loudspeakers, analogue components, room boundaries, high sound levels and human bodies. Their character depended on interactions among all of these.

Digital computation can approximate analogue behaviour, including frequency and phase response, nonlinear distortion, compression and cabinet resonances. But an accurate model needs reliable input data. Even perfect modelling cannot overcome the limitations of the playback equipment: headphones cannot recreate the bodily experience of a large sound system moving air and exciting a dance floor.

**Do not make authentic analogue sound reproduction a requirement for the first release.**

Instead, separate the work into three layers:

| Layer | Purpose | Initial priority |
|---|---|---|
| Spatial architecture | Room geometry, materials, layout, lighting and speaker placement | Essential |
| Electroacoustic architecture | Drivers, cabinet geometry, horn paths, crossovers, amplification and routing | Essential |
| Acoustic response | Predicted propagation, reflections, interference and optional listening simulations | Experimental |

This preserves the analogue knowledge without pretending to recreate an analogue experience. A sufficiently accurate cabinet or room model may also inform future physical builds or installations, but it is not a certified construction drawing.

## 4. User experience

A digital museum with an engineering workbench, rather than a game or an audio plugin.

### Explore mode

- Walk through a historically specified version of the venue using a desktop browser.
- Switch between interior views, plan views and sectional cutaways.
- Identify original equipment and architectural features by selecting them.
- Toggle the lighting, walls and speaker systems to expose the hidden infrastructure.

### Engineering mode

- Isolate each cabinet and rotate it as a three-dimensional object.
- Display exploded views and horn paths where the internal design is supported by evidence.
- Trace the signal path from source to amplification to each speaker group.
- Inspect dimensions, manufacturer details, material assumptions and references.
- Compare two venues using comparable plans, sections and system diagrams.

### Research mode

- Select an object to inspect the supporting archival evidence.
- Toggle uncertain or inferred geometry.
- Compare alternative interpretations and period configurations.
- Export research notes and model data where source rights permit.

The visual language should be restrained: architectural model, technical drawing, exhibition-quality photography and original 3D geometry. No invented period imagery or fabricated scans presented as primary evidence.

## 5. Evidence and provenance

A 3D model is a hypothesis expressed as geometry. It must be auditable.

Record every meaningful model parameter with:

- Source identifier, title, date, page/figure or photograph identifier and URL or archive reference.
- Historical date or date range to which the claim applies.
- Original measurement and unit, plus normalised SI value where applicable.
- Confidence and reasoning; optionally a range rather than a single value.
- Contradictory evidence and outstanding research questions.
- Rights and permission status for reproducing any underlying archival material.

Use four evidence states consistently:

| State | Meaning |
|---|---|
| Documented | Explicitly supported by reliable period material or physical measurement. |
| Corroborated | Supported by independent evidence, but not necessarily directly measured. |
| Inferred | Derived from photographs, scaling, related equipment or engineering constraints. |
| Unknown | No defensible value yet. Leave it unresolved or represent it as a clearly labelled placeholder. |

Reconstructing historically significant spaces requires more than collecting technical specifications. Seek accounts from designers, engineers, DJs and former patrons. Oral history is useful for interpreting the experience and checking visual plausibility, but cannot establish exact dimensions or frequency response on its own.

For public release, distinguish original model geometry and commentary from third-party photographs, proprietary drawings, recordings, logos and archival documents. Maintain rights status and obtain permissions where needed. Do not assume online availability grants republication rights.

## 6. Proposed technical architecture

Build an independent, versioned data layer before choosing a rendering or simulation engine. Treat this as a proposed architecture, not an assertion about the existing Robot Organ codebase.

```text
Archival source registry
          |
          v
Versioned venue + object specifications
          |
          +--> Parametric geometry / 3D assets
          +--> Equipment catalogue / signal-routing graph
          +--> Evidence and uncertainty annotations
          |
          v
Interactive architectural viewer
          |
          +--> Optional acoustic analysis and auralisation
```

### Core implementation options

- **Data:** JSON or YAML with validated schemas, unique identifiers and a common metre-based coordinate system.
- **Geometry:** Blender/Python or equivalent parametric tooling for authoring; glTF/GLB for delivery. Preserve dimensions and a reproducible source model, not just meshes.
- **Viewer:** a browser-based renderer such as Three.js, reusing appropriate existing Daneel components after repository inspection.
- **Signal architecture:** a graph of sources, processing, amplification and transducers; it need not execute audio in version one.
- **Provenance:** link geometry and system parameters to a versioned evidence registry. Keep source files and public-facing metadata distinct.

For later acoustic work, use a specialist numerical solver rather than having a language model invent the physics. Low-frequency room modes and interference may require wave-based approaches; higher-frequency reflections can often be estimated with geometrical acoustics. Cabinet simulations may use lumped-element, transfer-matrix or boundary-element methods as appropriate. [1][14]

Produce frequency-dependent spatial maps first. Add optional binaural auralisation only when the available data permits it, using appropriately qualified impulse responses and user-provided or licensed audio. Treat source directivity, phase, crossover settings, room absorption, crowd occupancy and the perforated dome as explicit inputs with uncertainty ranges. Validate solver behaviour against known test cases and measurements from surviving comparable equipment when available.

Notre-Dame acoustic digital-twin research demonstrates the relevance of calibrated models for cultural heritage. Its validation opportunity was stronger than ours because researchers had recordings and measured room responses. [1][2] We must not claim equivalent historical accuracy without equivalent evidence.

## 7. First release: Paradise Garage, 1980

### Phase A — dossier and measurement audit

1. Retrieve and transcribe the original 1980 engineering paper. Record each page and diagram.
2. Build a source inventory and establish which documents can be used publicly.
3. Extract the documented room outline and speaker topology. Check units and scale against independent archival evidence.
4. Inventory all cabinets and classify their external/internal dimensions and driver details by evidence status.
5. Identify unresolved assumptions that would materially affect geometry.

**Deliverable:** a source-linked, machine-readable venue dossier and annotated floor plan.

### Phase B — architectural prototype

1. Build a measured or explicitly approximate dance-floor shell.
2. Position documented speaker groups within it.
3. Model one representative Levan horn, using a simple exterior model until the internal geometry can be substantiated.
4. Add camera navigation, a plan view, cabinet selection and an evidence inspector.
5. Check geometry against the floor plan and period photographs; correct discrepancies before adding detail.

**Deliverable:** an explorable, recognisable, historically labelled room and system model.

### Phase C — technical exhibition

Add the equipment catalogue, cutaways, routing diagrams and uncertainty overlays. Invite informed review from people familiar with the venue and its equipment. Publish a dated revision with corrections documented.

### Phase D — The Saint and optional acoustics

Reuse the same model and evidence schema for The Saint. Add its dome, distributed system and lighting geometry. Evaluate the credibility and cost of acoustic simulations independently of the architectural release.

### Acceptance criteria for the first public prototype

- Historical configuration and date are explicit.
- Spatial model and speaker locations can be traced back to documented or labelled inferred evidence.
- Major dimensions are checked against their sources; contradictory values are retained as such.
- At least one speaker cabinet can be inspected individually.
- Unknown internals are not fabricated.
- Desktop controls work, the model loads reliably and source links are legible.
- No claim of authentic sound reproduction.

## 8. Handover to Claude

**Objective:** inspect the existing Daneel/Robot Organ repository, then scope and implement Phase A and a minimal Phase B prototype. Work incrementally. Do not expand into an audio-emulation engine before the architectural model and evidence pipeline are established.

1. Inspect the repository, current rendering stack, architecture conventions and reusable components. Do not assume any specific solver or framework is already present.
2. Read the primary sources below. Separate directly observed facts from tertiary descriptions. Create a source manifest and research questions list.
3. Propose a data schema for venue snapshots, equipment, geometry parameters, source citations and evidence status. Include test fixtures for unit conversions and provenance.
4. Build the first reproducible model of the documented Paradise Garage layout. Where scale is unsupported, show the limitation explicitly rather than invent dimensions.
5. Implement a basic interactive architectural viewer with plan, perspective and equipment inspection. Keep it independent of future acoustic solver choices.
6. Add tests for missing references, invalid units, model dimensions and reproducible asset generation. Report what is verified, approximate or missing.
7. Stop at the first working, evidence-linked prototype for review. Present proposed next steps and research gaps; do not start The Saint or auralisation without agreement.

Suggested research outputs: `sources`, `venue-snapshots`, `equipment`, `geometry`, `tests` and `research-notes`. Suggested naming rather than a mandated repository structure.

## 9. Long-term direction

Once the methodology is proven, investigate further sound-system histories: The Loft, The Warehouse, the Haçienda and early Ministry of Sound. A collection could offer comparative exhibitions, educational tools and collaborations with surviving system designers, institutions and manufacturers. Spatial computing is a natural extension, but not a prerequisite.

The project succeeds if it becomes a credible record of how remarkable rooms and remarkable sound systems were built — even if it never produces a historically authentic audio waveform.

## References and research leads

Sources are starting points. Claims must be checked against the relevant primary document during Phase A; the availability of a source does not establish completeness or reproduction rights.

1. Brian F. G. Katz et al., *The Past Has Ears at Notre-Dame: Acoustic digital twins for research and narration* (2024). [DOI: 10.1016/j.daach.2024.e00369](https://doi.org/10.1016/j.daach.2024.e00369).
2. Acoustical Society of America, [Reconstructing the Acoustics of Notre Dame](https://acousticalsociety.org/reconstructing-the-acoustics-of-notre-dame/); and B. N. Postma and B. F. G. Katz, [Perceptive and objective evaluation of calibrated room acoustic simulation auralizations](https://pubmed.ncbi.nlm.nih.gov/28040011/) (2016).
3. NYC LGBTQ Historic Sites Project, [Paradise Garage](https://www.nyclgbtsites.org/site/paradise-garage/).
4. NYU NYC Disco Archive, [Paradise Garage Collection](https://sites.google.com/view/nycdisco/paradise-garage-collection).
5. Richard Long and Alan Fierstein, *State of the Art Discotheque Sound Systems: Acoustics & System Design at New York's Paradise Garage*, AES convention (1980). [Original scanned engineering paper](https://www.acoustilog.com/disco1.html). Primary technical source.
6. Acoustilog, [The Paradise Garage](https://www.acoustilog.com/mobile/garage.html). First-person engineering account from the original acoustician's firm.
7. In Sheep's Clothing, [A Look Inside the Hi-Fi Equipment behind Paradise Garage](https://insheepsclothinghifi.com/a-look-inside-the-hi-fi-equipment-behind-paradise-garage/). Secondary equipment overview; verify specifications independently.
8. NYC LGBTQ Historic Sites Project, [The Saint](https://www.nyclgbtsites.org/site/the-saint/).
9. Red Bull Music Academy, [Nightclubbing: New York City's The Saint](https://daily.redbullmusicacademy.com/2015/07/nightclubbing-the-saint/) (2015). Historical reporting and interviews.
10. Greg Prince, *The Sounds of New York's Nightlife*, Sound & Communications, October 1987, p. 26 onwards. [Contemporary technical trade publication](https://www.worldradiohistory.com/Archive-All-Audio/Sound-and-Communication/80s/Sound-%26-Communications-1987-10.pdf). Review the article and distinguish original printed figures from OCR errors.
11. NYU Fales Library, [Tim Smith Collection on The Saint, MSS.418](https://findingaids.library.nyu.edu/fales/mss_418/all/). Archival finding aid, not proof of access to every technical drawing.
12. Wax Poetics, [The Saint — Architectural Booklet (early 1980s)](https://waxpoetics.com/products/the-saint-architectural-booklet-early-1980s). Evidence of surviving architectural documentation; the listed copy was sold out when checked.
13. Lucas Hilderbrand, *The Bars Are Ours*, plate 7, reproducing the May 1981 *After Dark* architectural section. [Publisher preview](https://api.pageplace.de/preview/DT0400.9781478027287_A49264345/preview-9781478027287_A49264345.pdf#page=34).
14. R&D Team, [AKABAK electro-mechano-acoustic simulation](https://www.randteam.de/AKABAK3/Index.html). Example of specialist boundary-element and lumped-element approaches, not a mandated dependency.

---

**Working definition:** Acoustic Archaeology is the evidence-led reconstruction of historically significant acoustic environments, including the spaces, technologies and cultural practices through which sound was experienced.
