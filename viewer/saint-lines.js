// The Saint (1980), walk-in line drawing. Geometry: the Blender model (tools/saint_blender.py -> saint-model.glb),
// drawn as hidden-line edges. Line style carries the evidence: solid = from drawings and records, dashed = placed
// from photos and testimony, grey = the 1926 theatre, amber dashed = sound. Scroll moves the camera on rails along
// the route from the Second Avenue door to the dance floor. Speakers: the 16 subs are drawn (count documented);
// treble and catwalk speakers are drawn as zones, since their counts and positions are unknown.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const FT = 0.3048;
const B = (x, y, z) => new THREE.Vector3(x, z, -y);            // model frame (Z up) -> three (Y up)
const DCX = -191.4 * FT, YC = 41.75 * FT, LOUNGE = -3 * FT, DANCE = LOUNGE + 21.3 * FT, R = 38 * FT;
const MID = LOUNGE + 9.5 * FT, XJ = DCX - R + 10 * FT, XS = DCX - R - 8 * FT, GM = DANCE - 5.5 * FT;
const BG = 0x07080b, INK = 0xe9e7e1, DIM = 0x7d828c, AMBER = 0xf0a83c, RED = 0xff4a4a, ROUTE = 0x7fd7ff;

// ---------- the route, street door to the middle of the floor (I: ramp routes and stairs from photos) ----------
const ang = Math.PI + Math.PI / 6;
const ROUTE_PTS = [
  [0.6, 11.3, 0], [-17, 11.3, 0], [-30.7, 11.3, 0], [-35.5, 12.3, 0], [-38.1, 14, 0], [-40.5, 16.5, LOUNGE],
  [-39.4, 20.05, LOUNGE], [-42.5, 20.05, LOUNGE + 0.3], [-60.2, 20.05, MID], [-63.8, 16.5, MID], [XJ, YC, MID],
  [XS + 1.5, YC, GM], [XS, YC, GM], [XS + 0.6, YC - 1.8, GM],
  [DCX + (R + 0.3) * Math.cos(ang), YC + (R + 0.3) * Math.sin(ang), DANCE],
  [DCX - 6, YC - 2.5, DANCE], [DCX, YC, DANCE],
].map(p => B(p[0], p[1], p[2] + 0.06));

// ---------- stops: camera (model frame), lens, route fraction, caption ----------
const STOPS = [
  { pos: [-44, -40, 12], at: [-44, YC + 3, 7], lens: 17, r: 0, n: 'The building in section',
    p: 'The 1926 Commodore Theater, later the Fillmore East, cut down the middle. In 1980 the Saint built a 76 ft dome on a steel table about 18 ft up, with a lounge underneath. Scroll to walk in.',
    ev: 'Theatre: Wiseman 1925 drawings, 1988 survey, Mueller plan and section. Saint levels: Industrial Design, Jan/Feb 1981, p.34.' },
  { pos: [22, -2, 1.7], at: [0, 11.3, 6.5], lens: 22, r: 0.02, n: 'Second Avenue',
    p: 'Members came in off Second Avenue through the arched door of the old theatre front, 24 ft wide.',
    ev: 'Front: Charles Terrell\'s 1980 elevation.' },
  { pos: [-8, 4, 4.5], at: [-36, 12.5, 0.6], lens: 18, r: 0.16, n: 'Lobby and coat check',
    p: 'A 100 ft passage runs back to the auditorium. Two sections of automated coat racks stood between the lobby and the lounge.',
    ev: 'Passage: Mueller plan, 1988 survey. Coat racks: ID 1981 p.33; their layout is placed.' },
  { pos: [-37.8, 13.7, 0.8], at: [-66, 13.7, 2.6], lens: 16, r: 0.3, n: 'The lounge, under the dance floor',
    p: 'A low dark room in the old orchestra, under the steel table that carries the dance floor. Air ducts run under the deck. Carpeted islands and cubes, a few heavy posts, and juice bars.',
    ev: 'ID 1981 pp.31, 34 (sections, two photos, caption on the cubes); Tim Smith photos. Post grid, island layout and the two juice bars are placed: sources say only "several juice bars".', labels: ['ducts', 'table'] },
  { pos: [-47.5, 20.05, 2.1], at: [-66.9, 12.7, 3.0], lens: 17, r: 0.52, n: 'The ramps',
    p: '"Two lengthy ramps joining at a grand staircase leading to the dome level", in steel grating, edged with some 400 ft of ruby neon.',
    ev: 'Words: ID 1981 p.33-34. Routes and heights are placed from the photos.' },
  { pos: [XS + 7, YC - 10, LOUNGE + 2.2], at: [XS - 3, YC + 2, GM - 0.5], lens: 15, r: 0.72, n: 'The grand staircase, over the bar',
    p: 'The stair climbs in the strip between the dome and the old stage. The bar ran across the stage: a long counter with a lit edge, a back bar of bottles, and behind it a tall chain curtain with two glowing glass-block panels and a rain of tiny lights.',
    ev: 'Bar in the stage area: ID 1981 p.34 plan; Metro Guys 2019; Tim Smith photos of the back bar. Sizes are read off the photos.' },
  { pos: [-67.5, 8.0, DANCE + 1.7], at: [-55, 13.5, DANCE + 3.5], lens: 16, r: 0.86, n: 'Up onto the floor',
    p: 'You come up through one of the back entrances, past the riser, into the dome. The floor was parquet, painted black.',
    ev: 'Four entrances: Metro Guys 2019. Parquet: Robbie Leslie, 2018.' },
  { pos: [DCX + 6, YC - 3, DANCE + 1.7], at: [DCX - R + 2, YC, DANCE + 4], lens: 15, r: 1, n: 'Under the dome',
    p: 'A 76 ft perforated aluminium dome by Spitz, ribs and hoops. In the middle, the light tower: a wide saucer of lamps on one column, the Spitz star projector on top. Light banks on poles ring the edge. At the stage end the DJ booth, 20 ft wide and 9 ft high, sits in the riser: the only fixed point in a round room.',
    ev: 'ID 1981 pp.30, 32, 34; Tim Smith photos of the booth, the tower and the rim light banks.', labels: ['booth'] },
  { pos: [-128 * FT, YC - 22 * FT, 49 * FT], at: [DCX + 4 * FT, YC + 3 * FT, DANCE + 2 * FT], lens: 20, r: 1, n: 'The balcony',
    p: 'The old upper balcony was kept, above and outside the dome. From here you looked down at the dance floor through the perforated skin. It was the dark part of the club, where men went to rest and, by the mores of the time, for sex.',
    ev: 'Balcony kept: 1980 gutting photos, ID 1981 p.34 section. Its use: Wikipedia and members\' accounts. Seating left as the 1926 steps.' },
  { pos: [DCX + 24, YC - 26, DANCE + 13], at: [DCX, YC, DANCE + 3], lens: 20, r: 1, sound: true, n: 'The sound',
    p: '336 speakers in 96 groups, split into four quadrants. 16 sub-bass cabinets under the riser; treble speakers on acrylic just inside the skin, aimed at the dancers; long cabinets on a catwalk outside the dome. The club claimed 146 dB at the centre and 105 dB at the edge.',
    ev: 'ID 1981 pp.30, 32; Leslie 2018. Drawn: the 16 subs (count documented, spacing placed). Treble and catwalk speakers: zones only, their counts are unknown.', labels: ['subs', 'hf', 'catwalk', 'db'] },
  { pos: [DCX + 6, YC - 3, DANCE + 1.7], at: [DCX - R + 2, YC, DANCE + 4], lens: 15, r: 1, lit: 1, n: 'The same room, lit',
    p: 'The drawing filled in: black parquet, the perforated dome, the light tower and the mirror ball under the hatch. Rendered from the same model.',
    ev: 'Render: Blender/Cycles from the model. Light and colour are an impression, not evidence.' },
  { pos: [DCX + 6, YC - 3, DANCE + 1.7], at: [DCX - R + 2, YC, DANCE + 4], lens: 15, r: 1, lit: 1, play: true, n: 'Saturday night',
    p: 'Madleen Kane, "Forbidden Love" (1979). The music turns round the dome by quadrant, as the Saint\'s system did; the subs in the riser hit on the kick; the treble zone answers the hi-hats. Late in the track the stars come on.',
    ev: 'The light follows a beat map of the track. Quadrants, subs and treble zone are documented (ID 1981); the colours and patterns are invented.' },
];
const N = STOPS.length;

// ---------- renderer ----------
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setClearColor(BG, 1);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 0.05, 1500);

const mat = {
  shell: new THREE.LineBasicMaterial({ color: DIM, transparent: true }),
  doc: new THREE.LineBasicMaterial({ color: INK, transparent: true }),
  inf: new THREE.LineDashedMaterial({ color: INK, dashSize: 0.35, gapSize: 0.22, transparent: true }),
  sound: new THREE.LineDashedMaterial({ color: AMBER, dashSize: 0.3, gapSize: 0.18, transparent: true }),
  neon: new THREE.LineBasicMaterial({ color: RED, transparent: true }),
};
const fill = new THREE.MeshBasicMaterial({ color: BG, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, side: THREE.DoubleSide });

const SKIP = /^(bar_fairy|bar_starburst|flowers_|gobo_|monitor_screen|light_bank_lamps|hf_|coffin|stars|dome_frame|dome_skin|duct_|street_|ground_|earth|sidewalk|lamp_pole|lions_corner|ratners|north_2nd_ave|across_|behind_north)/;
const SAINT = /^(light_bank|back_stair|monitor_|dome_cove|star_projector|upper_balcony|balcony_front_rail|dome_|platform_deck|dance_floor|riser_|zenith|deck_neon|catwalk|mast_|light_ring|ring_arm|fixture_|star_projector|mirror_ball|ball_chain|lounge_floor|lounge_step|column_|footing_|v_strut|hub_column|ramp|junction|grand_|strip_flight|landing|island_|cube_|banquette|bar_|juice_bar|coat_rack|lockers|spiral|booth_|turntable|mixer|sub_|strobe_|tower_tweeter)/;
const SOUND = /^(sub_|strobe_|tower_tweeter)/;
const INF = /^(light_bank|back_stair|monitor_|column_|footing_|v_strut|hub_column|ramp|junction|grand_|strip_flight|landing|island_|cube_|banquette|bar_|juice_bar|coat_rack|lockers|spiral|turntable|mixer|lounge_step|rear_floor|catwalk_hanger)/;
const DOC = /^(upper_balcony|balcony_front_rail|platform_deck|dance_floor|riser_|dome_base_band|zenith|deck_neon|catwalk|mast_|light_ring|ring_arm|fixture_|star_projector|mirror_ball|ball_chain|lounge_floor|booth_)/;

function lines(geom, m) { const l = new THREE.LineSegments(geom, m); if (m.isLineDashedMaterial) l.computeLineDistances(); return l; }
const group = new THREE.Group(); scene.add(group);

const gltf = await new GLTFLoader().loadAsync('saint-model.glb?v=5');
gltf.scene.updateMatrixWorld(true);
const meshes = [];
gltf.scene.traverse(o => { if (o.isMesh) meshes.push(o); });
for (const o of meshes) {
  let n = o, name = o.name, south = false;
  while (n) { if (n.userData && n.userData.south) south = true; if (n.name && n.name !== 'Scene') name = n.name; n = n.parent === gltf.scene ? null : n.parent; }
  name = (o.parent && o.parent !== gltf.scene && !o.name.match(/[a-z]/i)) ? o.parent.name : o.name;
  if (SKIP.test(name) || /_w_|_wy_/.test(name)) continue;
  const saint = SAINT.test(name);
  if (south && !saint) continue;                    // the theatre is cut on the centre line; the Saint is drawn whole
  const m = o.material && /red_line/.test(o.material.name) ? mat.neon
    : SOUND.test(name) ? mat.sound : INF.test(name) ? mat.inf : DOC.test(name) ? mat.doc : saint ? mat.doc : mat.shell;
  const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
  group.add(lines(new THREE.EdgesGeometry(g, 24), m));
  const f = new THREE.Mesh(g, fill); f.renderOrder = -1; group.add(f);
}

// ---------- drawn natively: dome ribs and hoops, ducts, sound zones ----------
const P = (pts, m, closed) => { const g = new THREE.BufferGeometry().setFromPoints(closed ? [...pts, pts[0]] : pts); const l = new THREE.Line(g, m); if (m.isLineDashedMaterial) l.computeLineDistances(); group.add(l); return l; };
const circle = (cx, cy, z, r, m, seg = 128) => P([...Array(seg)].map((_, k) => B(cx + r * Math.cos(2 * Math.PI * k / seg), cy + r * Math.sin(2 * Math.PI * k / seg), z)), m, true);
const el0 = Math.asin(4 * FT / R), el1 = Math.asin(0.995);
for (let k = 0; k < 36; k++) {                       // meridian ribs (count read off the 1981 photos)
  const a = 2 * Math.PI * k / 36, pts = [];
  for (let j = 0; j <= 24; j++) { const e = el0 + (el1 - el0) * j / 24; pts.push(B(DCX + R * Math.cos(e) * Math.cos(a), YC + R * Math.cos(e) * Math.sin(a), DANCE + R * Math.sin(e))); }
  P(pts, mat.doc);
}
for (let j = 0; j <= 13; j++) { const e = el0 + (el1 - el0) * j / 13; circle(DCX, YC, DANCE + R * Math.sin(e), R * Math.cos(e), mat.doc); }
const skin = new THREE.Mesh(new THREE.SphereGeometry(R, 64, 32, 0, Math.PI * 2, 0, Math.PI / 2 - el0),
  new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.035, depthWrite: false, side: THREE.DoubleSide }));
skin.position.copy(B(DCX, YC, DANCE)); group.add(skin);
const DZ = DANCE - 0.6 - 0.61 - 0.1;                 // ring ducts under the deck (ID 1981 sections)
for (const rr of [28.5 * FT, 33.5 * FT]) for (const [dr, dz] of [[0, 0.61], [0, -0.61], [0.61, 0], [-0.61, 0]]) circle(DCX, YC, DZ + dz, rr + dr, mat.shell);
const zones = [];
for (const e of [22, 42].map(d => d * Math.PI / 180)) for (const d of [-0.12, 0.12]) zones.push(circle(DCX, YC, DANCE + (R - 0.3) * Math.sin(e + d), (R - 0.3) * Math.cos(e + d), mat.sound));
const HC = 23.6 * FT, RC = Math.sqrt(R * R - HC * HC);
for (const [dr, dz] of [[0.6, 0.05], [1.3, 0.05], [0.6, 0.65], [1.3, 0.65]]) zones.push(circle(DCX, YC, DANCE + HC + dz, RC + dr, mat.sound));

// ---------- the route ----------
const curve = new THREE.CatmullRomCurve3(ROUTE_PTS, false, 'centripetal', 0.2);
const routePts = curve.getSpacedPoints(600);
const routeLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints(routePts), new THREE.LineBasicMaterial({ color: ROUTE }));
scene.add(routeLine);
const marker = new THREE.Mesh(new THREE.SphereGeometry(0.22, 16, 8), new THREE.MeshBasicMaterial({ color: ROUTE }));
scene.add(marker);

// ---------- labels (canvas sprites) ----------
function label(text, x, y, z, color = '#e9e7e1') {
  const c = document.createElement('canvas'), s = 2; const ctx = c.getContext('2d');
  ctx.font = `${13 * s}px -apple-system,Helvetica,sans-serif`; const w = ctx.measureText(text).width + 12 * s;
  c.width = w; c.height = 22 * s; ctx.font = `${13 * s}px -apple-system,Helvetica,sans-serif`;
  ctx.fillStyle = 'rgba(7,8,11,.75)'; ctx.fillRect(0, 0, c.width, c.height); ctx.fillStyle = color; ctx.textBaseline = 'middle'; ctx.fillText(text, 6 * s, c.height / 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false, transparent: true }));
  sp.position.copy(B(x, y, z)); sp.userData.aspect = c.width / c.height; sp.renderOrder = 10; sp.visible = false; scene.add(sp); return sp;
}
const LABELS = {
  ducts: [label('air ducts', DCX + 28.5 * FT * 0.7, YC + 28.5 * FT * 0.7, DZ - 1.0)],
  table: [label('steel table under the dance floor', DCX - 3, YC + 3, DANCE - 2.2)],
  booth: [label('DJ booth, 20 × 9 ft', DCX - R + 2.4, YC, DANCE + 3.4)],
  subs: [label('16 subs in the riser', DCX + R - 1.5, YC - 4, DANCE + 1.2, '#f0a83c')],
  hf: [label('treble speakers inside the skin (zone)', DCX - 4, YC - R * 0.6, DANCE + R * 0.55, '#f0a83c')],
  catwalk: [label('cabinets on the catwalk outside (zone)', DCX + RC * 0.5, YC - RC * 0.95, DANCE + HC + 1.6, '#f0a83c')],
  db: [label('146 dB at the centre · 105 dB at the edge (claimed)', DCX, YC, DANCE + 0.9, '#f0a83c')],
};

// ---------- the night: light show over the lit render, driven by the track's beat map ----------
// Documented: four quadrants, subs in the riser, treble just inside the skin (ID 1981). Invented: colours, patterns.
const show = new THREE.Group(); show.visible = false; scene.add(show);
const add = (geom, color) => { const m = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }); const o = new THREE.Mesh(geom, m); o.position.copy(B(DCX, YC, DANCE)); show.add(o); return o; };
const QCOL = [0xff2a6d, 0x3d7bff, 0xffb02e, 0x9b3dff];
const quads = QCOL.map((c, k) => add(new THREE.SphereGeometry(R - 0.45, 32, 16, k * Math.PI / 2, Math.PI / 2, 0.12, Math.PI / 2 - el0 - 0.12), c));
const treble = add(new THREE.SphereGeometry(R - 0.5, 64, 8, 0, Math.PI * 2, Math.PI / 2 - 0.82, 0.48), 0xd9ecff);
const subs = add(new THREE.TorusGeometry(R - 6.6 * FT, 0.12, 6, 96), 0xffa040); subs.rotation.x = Math.PI / 2; subs.position.y += 0.35;
const floorWash = add(new THREE.CircleGeometry(R - 7 * FT, 64), 0xff3d8b); floorWash.rotation.x = -Math.PI / 2; floorWash.position.y += 0.04;
// stars and mirror-ball spots, on the inside of the dome
const starGeo = new THREE.BufferGeometry(), sp = [];
for (let k = 0; k < 1400; k++) { const u = Math.random() * 2 * Math.PI, v = Math.asin(0.08 + 0.92 * Math.random()); sp.push(...B((R - 0.6) * Math.cos(v) * Math.cos(u), (R - 0.6) * Math.cos(v) * Math.sin(u), (R - 0.6) * Math.sin(v)).toArray()); }
starGeo.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xfff4dc, size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
stars.position.copy(B(DCX, YC, DANCE)); show.add(stars);
const spotGeo = new THREE.BufferGeometry(), ss = [];
for (let k = 0; k < 260; k++) { const u = Math.random() * 2 * Math.PI, v = 0.15 + Math.random() * 1.2; ss.push(...B((R - 0.7) * Math.cos(v) * Math.cos(u), (R - 0.7) * Math.cos(v) * Math.sin(u), (R - 0.7) * Math.sin(v)).toArray()); }
spotGeo.setAttribute('position', new THREE.Float32BufferAttribute(ss, 3));
const spots = new THREE.Points(spotGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 4, sizeAttenuation: false, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
spots.position.copy(B(DCX, YC, DANCE)); show.add(spots);

let TRACK = null; fetch('saint-track.json').then(r => r.json()).then(j => TRACK = j);
const audio = document.getElementById('track'), playBtn = document.getElementById('play');
let playing = false;
playBtn.onclick = () => { audio.paused ? audio.play() : audio.pause(); };
audio.onplay = () => { playing = true; playBtn.textContent = '❚❚ Pause'; };
audio.onpause = audio.onended = () => { playing = false; playBtn.textContent = '▶ Play Forbidden Love'; };
const clock0 = performance.now();
function showFrame(lit, isPlayStop) {
  show.visible = lit > 0.01;
  if (!show.visible) return;
  let tt, bass, mid, high, beat;
  if (playing && TRACK) {
    tt = audio.currentTime; const f = Math.min(TRACK.bass.length - 1, Math.floor(tt * TRACK.fps));
    bass = TRACK.bass[f]; mid = TRACK.mid[f]; high = TRACK.high[f];
    let lo = 0, hi = TRACK.beats.length; while (lo < hi) { const m = (lo + hi) >> 1; TRACK.beats[m] <= tt ? lo = m + 1 : hi = m; } beat = lo;
  } else {                                           // silent: a steady 128.6 BPM pulse
    tt = (performance.now() - clock0) / 1000; const ph = (tt * 128.57 / 60); beat = Math.floor(ph);
    const fr = ph - beat; bass = Math.exp(-fr * 6); mid = 0.35 + 0.15 * Math.sin(tt * 0.7); high = 0.3 * Math.exp(-((fr * 2) % 1) * 8);
  }
  const k = isPlayStop ? 1 : 0.25;                    // a hint of life on the "lit" stop, the full show on "Saturday night"
  const q = Math.floor(beat / 4) % 4;                 // the music turns round the dome a quadrant per bar
  quads.forEach((o, j) => { const target = (j === q ? 0.10 + 0.22 * mid : 0.015) * k * lit; o.material.opacity += (target - o.material.opacity) * 0.25; });
  subs.material.opacity = Math.pow(bass, 2.2) * 0.9 * k * lit;
  floorWash.material.opacity = Math.pow(bass, 3) * 0.18 * k * lit;
  treble.material.opacity = Math.pow(high, 2) * 0.22 * k * lit;
  const late = TRACK && playing ? Math.min(1, Math.max(0, (tt - TRACK.duration * 0.62) / 12)) : 0;
  stars.material.opacity = (isPlayStop ? 0.25 + 0.75 * late : 0.15) * lit;
  spots.material.opacity = (isPlayStop ? 0.35 + 0.5 * high : 0.1) * lit;
  spots.rotation.y = tt * 0.12;
}

// ---------- captions and scroll ----------
const spacer = document.createElement('div'); spacer.style.height = `${N * 100}vh`; document.body.append(spacer);
const capN = document.querySelector('.cap .n'), capH = document.querySelector('.cap h2'), capP = document.querySelector('.cap p'), capE = document.querySelector('.cap .ev');
const prev = document.getElementById('prev'), next = document.getElementById('next');
let shown = -1;
function caption(i) {
  if (i === shown) return; shown = i; const s = STOPS[i];
  capN.textContent = `${i + 1} / ${N}`; capH.textContent = s.n; capP.textContent = s.p; capE.textContent = s.ev;
  prev.disabled = i === 0; next.disabled = i === N - 1;
  for (const [k, arr] of Object.entries(LABELS)) arr.forEach(sp => sp.visible = (s.labels || []).includes(k));
  playBtn.style.display = s.play ? 'block' : 'none';
  if (!s.play && playing) audio.pause();
}
const litImg = document.getElementById('lit');
fill.transparent = true; routeLine.material.transparent = true; marker.material.transparent = true;
const go = i => scrollTo({ top: Math.max(0, Math.min(N - 1, i)) * innerHeight, behavior: 'smooth' });
prev.onclick = () => go(Math.round(scrollY / innerHeight) - 1);
next.onclick = () => go(Math.round(scrollY / innerHeight) + 1);
addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); next.onclick(); } if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); prev.onclick(); } });
window.saintLines = { go: i => { scrollTo(0, i * innerHeight); } };

const fovOf = lens => {                              // vertical 24 mm sensor at 16:9; wider windows keep the horizontal view
  const v = 2 * Math.atan(12 / lens), a = camera.aspect, ai = 16 / 9;
  return (a > ai ? 2 * Math.atan(Math.tan(v / 2) * ai / a) : v) * 180 / Math.PI;
};
const ease = f => { const x = Math.min(1, Math.max(0, (f - 0.15) / 0.7)); return x * x * (3 - 2 * x); };
const tmpA = new THREE.Vector3(), tmpB = new THREE.Vector3();
const AT = new URLSearchParams(location.search).get('at');   // for screenshots: fix the walk at a stop
function frame() {
  const t = AT !== null ? +AT : Math.min(N - 1, Math.max(0, scrollY / innerHeight));
  const i = Math.min(N - 2, Math.floor(t)), e = ease(t - i);
  const a = STOPS[i], b = STOPS[i + 1];
  camera.position.lerpVectors(B(...a.pos), B(...b.pos), e);
  tmpA.lerpVectors(B(...a.at), B(...b.at), e); camera.lookAt(tmpA);
  camera.fov = fovOf(a.lens + (b.lens - a.lens) * e); camera.updateProjectionMatrix();
  const r = a.r + (b.r - a.r) * e;
  marker.position.copy(curve.getPointAt(Math.min(1, r))); marker.visible = r > 0.005;
  routeLine.geometry.setDrawRange(0, Math.max(2, Math.round(r * routePts.length)));
  caption(Math.round(t));
  const lit = (a.lit || 0) + ((b.lit || 0) - (a.lit || 0)) * e, sound = (a.sound ? 1 : 0) + ((b.sound ? 1 : 0) - (a.sound ? 1 : 0)) * e;
  const base = (1 - 0.84 * sound) * (1 - lit);
  for (const m of [mat.shell, mat.doc, mat.inf, mat.neon]) m.opacity = base;
  mat.sound.opacity = 1 - lit; routeLine.material.opacity = (1 - 0.7 * sound) * (1 - lit); marker.material.opacity = 1 - lit;
  fill.opacity = 1 - lit; skin.visible = lit < 0.99; group.visible = lit < 0.995;
  renderer.setClearColor(BG, 1 - lit); litImg.style.opacity = lit;
  showFrame(lit, Math.round(t) === N - 1 && AT === null ? true : Math.round(t) === N - 1);
  for (const arr of Object.values(LABELS)) for (const sp of arr) {
    const d = camera.position.distanceTo(sp.position) * 0.028; sp.scale.set(d * sp.userData.aspect, d, 1);
  }
  renderer.render(scene, camera);
}
function resize() { renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();
document.getElementById('load').remove();
if (/^#\d+$/.test(location.hash)) scrollTo(0, +location.hash.slice(1) * innerHeight);
renderer.setAnimationLoop(frame);
