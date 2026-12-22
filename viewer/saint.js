// Arrival at The Saint: Second Avenue at night, the 1980 front, the old auditorium and the dome.
// Geometry comes from saint.json (tools/saint_building.py), itself from Terrell's 1980 drawings
// and the city's lot records. Neighbours, lamps, figures, stars and light are scenery.
// No loudspeaker position is known: the sound shows as zones only.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const S = await fetch('saint.json').then(r => r.json());
const F = S.front, H = S.hall, D = S.dome;
const STATE = { documented: 0xecebe4, corroborated: 0x9fb8dc, inferred: 0xe08a4a, unknown: 0x7a7a7a };

const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x06070d);
scene.fog = new THREE.FogExp2(0x06070d, 0.011);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 800);

const evidence = [], fades = [], scenery = [];
const clay = (hex, rough = 0.9) => new THREE.MeshStandardMaterial({ color: hex, roughness: rough, metalness: 0 });
function tag(mesh, state) {
  mesh.userData.state = state; evidence.push(mesh);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}
function boxAt(x0, x1, y0, y1, z0, z1, mat) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(Math.abs(x1 - x0), Math.abs(y1 - y0), Math.abs(z1 - z0)), mat);
  m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  return m;
}
const steel = new THREE.MeshStandardMaterial({ color: 0x121212, roughness: 0.6 });

// ---------- the 1980 front (Terrell's elevation) ----------
const X0 = F.x0, W = F.width, T = 0.45;
const [, L2, L3, L4, ROOF, SHOULDER] = F.levels;
{
  const sh = new THREE.Shape();
  sh.moveTo(0, 0); sh.lineTo(W, 0); sh.lineTo(W, SHOULDER);
  // segmental gable: circle through both shoulders and the crown
  const half = W / 2, rise = F.gable_crown - SHOULDER, R = (half * half + rise * rise) / (2 * rise);
  const cy = F.gable_crown - R, a0 = Math.asin(half / R);
  for (let k = 0; k <= 24; k++) { const a = a0 - (2 * a0 * k) / 24; sh.lineTo(half + R * Math.sin(a), cy + R * Math.cos(a)); }
  sh.lineTo(0, SHOULDER); sh.lineTo(0, 0);
  // entry arch
  const e = F.entry, eh = new THREE.Path();
  const ew = (e.x1 - e.x0) / 2, er = e.crown - e.spring, eR = (ew * ew + er * er) / (2 * er), ecy = e.crown - eR, ea = Math.asin(ew / eR);
  eh.moveTo(e.x0, 0.0); eh.lineTo(e.x1, 0.0); eh.lineTo(e.x1, e.spring);
  for (let k = 0; k <= 16; k++) { const a = ea - (2 * ea * k) / 16; eh.lineTo(e.x0 + ew + eR * Math.sin(a), ecy + eR * Math.cos(a)); }
  eh.lineTo(e.x0, 0.0);
  sh.holes.push(eh);
  // three tall bays with round heads, two pointed niches
  for (const [a, b] of F.bays) {
    const p = new THREE.Path(), r = (b - a) / 2, [z0, z1] = F.bay_z;
    p.moveTo(a, z0); p.lineTo(b, z0); p.lineTo(b, z1 - r);
    for (let k = 0; k <= 10; k++) { const t = (Math.PI * k) / 10; p.lineTo(a + r + r * Math.cos(t), z1 - r + r * Math.sin(t)); }
    p.lineTo(a, z0); sh.holes.push(p);
  }
  for (const [a, b] of F.niches) {
    const p = new THREE.Path(), [z0, z1] = F.niche_z;
    p.moveTo(a, z0); p.lineTo(b, z0); p.lineTo(b, z1 - 0.4); p.lineTo((a + b) / 2, z1); p.lineTo(a, z1 - 0.4); p.lineTo(a, z0);
    sh.holes.push(p);
  }
  const g = new THREE.ExtrudeGeometry(sh, { depth: T, bevelEnabled: false });
  g.translate(X0, 0, -T);
  scene.add(tag(new THREE.Mesh(g, clay(0xd6c3a5)), F.levels_state));
  // trim: band at the second floor, pinnacles on the piers, rusticated base
  scene.add(tag(boxAt(X0 - 0.05, X0 + W + 0.05, L2 - 0.15, L2 + 0.25, 0.12, -T, clay(0xc9b28f)), F.bay_state));
  const piers = [F.bays[0][0] - 0.25, (F.bays[0][1] + F.bays[1][0]) / 2, (F.bays[1][1] + F.bays[2][0]) / 2, F.bays[2][1] + 0.25];
  for (const x of piers) {
    scene.add(tag(boxAt(X0 + x - 0.14, X0 + x + 0.14, F.bay_z[0], F.bay_z[1] + 0.6, 0.12, -T, clay(0xc9b28f)), F.bay_state));
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.9, 6), clay(0xc9b28f));
    cone.position.set(X0 + x, F.bay_z[1] + 1.05, 0.0); scene.add(tag(cone, F.bay_state));
  }
  for (let y = 0.6; y < L2 - 0.4; y += 0.6) scene.add(boxAt(X0, X0 + W, y - 0.02, y + 0.02, 0.01, -0.01, clay(0xb59d7c)));
}
// glazing: entry lit warm, tall bays with a faint violet glow from inside
const glowDoor = new THREE.MeshStandardMaterial({ color: 0xffe0b0, emissive: 0xffb870, emissiveIntensity: 0.75 });
const bayGlass = new THREE.MeshStandardMaterial({ color: 0x0b0b12, roughness: 0.2, metalness: 0.6, emissive: 0x3a1560, emissiveIntensity: 0.8 });
{
  const e = F.entry;
  scene.add(tag(boxAt(X0 + e.x0, X0 + e.x1, 0, e.crown, -T * 0.7, -T * 0.75, glowDoor), e.state));
  for (let k = 1; k < e.doors; k++) { const x = X0 + e.x0 + ((e.x1 - e.x0) * k) / e.doors; scene.add(boxAt(x - 0.04, x + 0.04, 0, e.spring, -T * 0.6, -T * 0.65, steel)); }
  scene.add(boxAt(X0 + e.x0, X0 + e.x1, e.spring - 0.05, e.spring + 0.05, -T * 0.6, -T * 0.65, steel));
  for (const [a, b] of F.bays) {
    scene.add(tag(boxAt(X0 + a, X0 + b, F.bay_z[0], F.bay_z[1], -T * 0.6, -T * 0.62, bayGlass), F.bay_state));
    for (let y = F.bay_z[0] + 0.8; y < F.bay_z[1] - 0.6; y += 0.8) scene.add(boxAt(X0 + a, X0 + b, y - 0.02, y + 0.02, -T * 0.55, -T * 0.6, steel));
    scene.add(boxAt(X0 + (a + b) / 2 - 0.02, X0 + (a + b) / 2 + 0.02, F.bay_z[0], F.bay_z[1], -T * 0.55, -T * 0.6, steel));
  }
}

// ---------- lobby building and the old auditorium (faded as we go in) ----------
function fadeMat(hex) { const m = clay(hex); m.transparent = true; fades.push(m); return m; }
const lobby = tag(boxAt(X0, X0 + W, 0, ROOF, -T, -F.lot_depth, fadeMat(0x7d6f60)), 'documented');
scene.add(lobby);
const wallT = 0.6;
const hallMat = fadeMat(0x6c635a);
const hall = tag(boxAt(H.x0 - wallT, H.x1 + wallT, H.floor_y, H.bearing_y, H.z_east, H.z_west - wallT, hallMat), H.state);
scene.add(hall);
{
  const w = H.x1 - H.x0 + 2 * wallT, rise = H.ridge_y - H.bearing_y;
  const sh = new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(w, 0), new THREE.Vector2(w / 2, rise)]);
  const g = new THREE.ExtrudeGeometry(sh, { depth: H.z_east - (H.z_west - wallT), bevelEnabled: false });
  g.translate(H.x0 - wallT, H.bearing_y, H.z_west - wallT);
  scene.add(tag(new THREE.Mesh(g, fadeMat(0x4d4640)), H.height_state));
}
const outline = new THREE.LineSegments(new THREE.EdgesGeometry(hall.geometry), new THREE.LineBasicMaterial({ color: STATE.inferred, transparent: true, opacity: 0 }));
outline.position.copy(hall.position); scene.add(outline);

// ---------- inside: surrounding floor, balcony, stage, the dome ----------
const inside = new THREE.Group(); scene.add(inside);
const hx0 = H.x0, hx1 = H.x1;
// the old orchestra floor, about 4 ft below the street (Wiseman 1925, Mueller), and the lounge set
// into the ground under the dome, 21.3 ft below the dance floor (Terrell). The lounge's extent is a placeholder.
const ORCH = -1.2, PIT0 = D.cz + D.radius + 10, PIT1 = D.cz - D.radius - 3;
inside.add(tag(boxAt(hx0, hx1, ORCH - 0.3, ORCH, H.z_east, PIT0, clay(0x2a2320)), 'inferred'));
inside.add(tag(boxAt(hx0, hx1, ORCH - 0.3, ORCH, PIT1, D.proscenium_z, clay(0x2a2320)), 'inferred'));
inside.add(tag(boxAt(hx0, hx1, D.lounge_y - 0.3, D.lounge_y, PIT0, PIT1, clay(0x30241e)), D.lounge_state));
for (const z of [PIT0, PIT1]) inside.add(tag(boxAt(hx0, hx1, D.lounge_y, ORCH, z - 0.15, z + 0.15, clay(0x221c1a)), 'unknown'));
{ // a walkway ring at the surrounding-floor level, read at one cut of the section; its full extent is not known
  const sh = new THREE.Shape(); sh.absarc(0, 0, D.radius + 3.2, 0, Math.PI * 2, false);
  const hole = new THREE.Path(); hole.absarc(0, 0, D.radius + 0.05, 0, Math.PI * 2, true); sh.holes.push(hole);
  const g = new THREE.ExtrudeGeometry(sh, { depth: 0.3, bevelEnabled: false, curveSegments: 64 }); g.rotateX(-Math.PI / 2);
  const ring = tag(new THREE.Mesh(g, clay(0x1b1820)), 'inferred'); ring.position.set(D.cx, D.surround_y - 0.3, D.cz); inside.add(ring);
}
{ // balcony: a wedge rising from its front to the east wall (heights are placeholders)
  const run = D.balcony_front_z - H.z_east;
  const sh = new THREE.Shape([new THREE.Vector2(0, 8.6), new THREE.Vector2(run, 3.4), new THREE.Vector2(run, 4.4), new THREE.Vector2(0, 9.6)]);
  const g = new THREE.ExtrudeGeometry(sh, { depth: hx1 - hx0, bevelEnabled: false });
  g.rotateY(-Math.PI / 2); g.translate(hx1, D.surround_y, H.z_east);
  inside.add(tag(new THREE.Mesh(g, clay(0x2a2430)), D.balcony_state));
}
// stage (gone by the 1990s; drawn at its 1926 level) and the proscenium arch, which the Saint kept
inside.add(tag(boxAt(hx0, hx1, H.stage_y - 0.3, H.stage_y, D.proscenium_z, H.z_west, clay(0x221e26)), H.stage_state));
{
  const P = H.proscenium, mid = (hx0 + hx1) / 2, hw = P.width / 2, top = H.bearing_y;
  const sh = new THREE.Shape([new THREE.Vector2(hx0, H.stage_y), new THREE.Vector2(hx1, H.stage_y), new THREE.Vector2(hx1, top), new THREE.Vector2(hx0, top)]);
  const hole = new THREE.Path(); hole.moveTo(mid - hw, H.stage_y); hole.lineTo(mid + hw, H.stage_y); hole.lineTo(mid + hw, P.spring);
  const rise = P.crown - P.spring, rr = (hw * hw + rise * rise) / (2 * rise), cyy = P.crown - rr, a0 = Math.asin(hw / rr);
  for (let k = 0; k <= 20; k++) { const a = a0 - (2 * a0 * k) / 20; hole.lineTo(mid + rr * Math.sin(a), cyy + rr * Math.cos(a)); }
  hole.lineTo(mid - hw, H.stage_y); sh.holes.push(hole);
  const g = new THREE.ExtrudeGeometry(sh, { depth: 0.6, bevelEnabled: false }); g.translate(0, 0, D.proscenium_z - 0.3);
  inside.add(tag(new THREE.Mesh(g, clay(0x8a7458)), P.state));
  // organ lofts each side of the proscenium at balcony level (1925); the Saint's amp room was in "the old organ loft"
  const lofts = [];
  for (const side of [-1, 1]) {
    const x0 = side < 0 ? hx0 : mid + hw + 0.8, x1 = side < 0 ? mid - hw - 0.8 : hx1;
    const m = new THREE.MeshStandardMaterial({ color: 0x3a3030, roughness: 0.8, emissive: 0x30ff90, emissiveIntensity: 0 });
    const loft = tag(boxAt(x0, x1, H.organ_loft_y, H.organ_loft_y + 3.2, D.proscenium_z + 0.3, D.proscenium_z + 3.3, m), S.sound.amp_room_state);
    inside.add(loft); lofts.push(m);
  }
  window.__lofts = lofts;
}

const dome = new THREE.Group(); dome.position.set(D.cx, D.y, D.cz); scene.add(dome);
const R = D.radius;
const skin = new THREE.Mesh(new THREE.SphereGeometry(R, 72, 36, 0, Math.PI * 2, 0, Math.PI / 2),
  new THREE.MeshStandardMaterial({ color: 0x9aa0b0, metalness: 0.85, roughness: 0.35, transparent: true, opacity: 0.16, side: THREE.DoubleSide, depthWrite: false }));
dome.add(tag(skin, D.state));
{ // the dome's frame as lines: meridians and rings
  const pts = [];
  for (let k = 0; k < 32; k++) { const a = (k / 32) * Math.PI * 2; for (let j = 0; j < 18; j++) { const t0 = (j / 18) * Math.PI / 2, t1 = ((j + 1) / 18) * Math.PI / 2; pts.push(R * Math.cos(t0) * Math.cos(a), R * Math.sin(t0), R * Math.cos(t0) * Math.sin(a), R * Math.cos(t1) * Math.cos(a), R * Math.sin(t1), R * Math.cos(t1) * Math.sin(a)); } }
  for (let j = 1; j < 9; j++) { const t = (j / 9) * Math.PI / 2; for (let k = 0; k < 64; k++) { const a0 = (k / 64) * Math.PI * 2, a1 = ((k + 1) / 64) * Math.PI * 2; pts.push(R * Math.cos(t) * Math.cos(a0), R * Math.sin(t), R * Math.cos(t) * Math.sin(a0), R * Math.cos(t) * Math.cos(a1), R * Math.sin(t), R * Math.cos(t) * Math.sin(a1)); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  dome.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xb8c4e0, transparent: true, opacity: 0.35 })));
}
// stars projected on the inside of the dome (the planetarium; star field is scenery)
const starMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.07, transparent: true, opacity: 0.9, sizeAttenuation: true });
{
  const n = 2600, pos = new Float32Array(n * 3);
  let r = 7;
  for (let k = 0; k < n; k++) {
    r = (r * 16807) % 2147483647; const u = r / 2147483647;
    r = (r * 16807) % 2147483647; const w = r / 2147483647;
    const a = u * Math.PI * 2, t = Math.asin(0.12 + 0.88 * w);
    pos.set([0.985 * R * Math.cos(t) * Math.cos(a), 0.985 * R * Math.sin(t), 0.985 * R * Math.cos(t) * Math.sin(a)], k * 3);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  dome.add(new THREE.Points(g, starMat));
}
// dance floor and the stepped perimeter tiers, broken by four stairs on the diagonals
const floorMat = new THREE.MeshStandardMaterial({ color: 0x15131c, roughness: 0.25, metalness: 0.3 });
dome.add(tag(new THREE.Mesh(new THREE.CircleGeometry(D.flat_radius, 72).rotateX(-Math.PI / 2), floorMat), D.state));
const tierMat = clay(0x24202c);
for (let k = 0; k < 3; k++) {
  const r0 = D.flat_radius + ((R - D.flat_radius) * k) / 3, r1 = D.flat_radius + ((R - D.flat_radius) * (k + 1)) / 3;
  for (let q = 0; q < 4; q++) {
    const sh = new THREE.Shape(), a0 = q * Math.PI / 2 + Math.PI / 4 + 0.09, a1 = (q + 1) * Math.PI / 2 + Math.PI / 4 - 0.09;
    sh.absarc(0, 0, r1, a0, a1, false); sh.absarc(0, 0, r0, a1, a0, true);
    const g = new THREE.ExtrudeGeometry(sh, { depth: 0.42 * (k + 1), bevelEnabled: false, curveSegments: 24 });
    g.rotateX(-Math.PI / 2);
    dome.add(tag(new THREE.Mesh(g, tierMat), D.tiers_state));
  }
}
// the platform: the dance floor stands on a steel frame over the lounge. Column positions are not
// drawn anywhere we can read, so the ring of columns is a placeholder (unknown)
const frameMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1e, roughness: 0.5, metalness: 0.6 });
const ly = D.lounge_y - D.y;                       // lounge floor, relative to the dance floor
{ const deck = tag(new THREE.Mesh(new THREE.CylinderGeometry(R, R, 0.5, 72), clay(0x201c24)), 'inferred'); deck.position.y = -0.26; dome.add(deck); }
for (let k = 0; k < 16; k++) {
  const a = (k / 16) * Math.PI * 2, r = R * 0.92;
  const c = tag(boxAt(-0.2, 0.2, ly, -0.5, -0.2, 0.2, frameMat), 'unknown');
  c.position.set(r * Math.cos(a), (ly - 0.5) / 2, r * Math.sin(a)); dome.add(c);
  if (k % 2 === 0) { const b = tag(boxAt(-0.12, 0.12, -1.1, -0.5, -R * 0.92, R * 0.92, frameMat), 'unknown'); b.rotation.y = -a; dome.add(b); }
}
const accent = new THREE.MeshBasicMaterial({ color: 0xff2a3a });
for (let k = 0; k < 8; k++) {   // red light lines on the frame: scenery, after the 2020 virtual tour
  const a = (k / 8) * Math.PI * 2 + 0.2, r = R * 0.92;
  const l = boxAt(-0.04, 0.04, -0.04, 0.04, -3.2, 3.2, accent); l.position.set(r * Math.cos(a), ly + 3.5 + (k % 2) * 2.5, r * Math.sin(a));
  l.rotation.set(0.6, -a + Math.PI / 2, 0.0); dome.add(l);
}
// lounge platforms about 2.5 and 4.5 ft above the lounge floor, and the double stair to the dance floor
// (heights from the section; positions and sizes are placeholders)
const loungeMat = clay(0x3a2a22);
dome.add(tag(boxAt(-7, 7, ly, ly + 0.76, -5, 5, loungeMat), 'inferred'));
dome.add(tag(boxAt(-4, 4, ly + 0.76, ly + 1.37, -3, 3, loungeMat), 'inferred'));
const lounge = new THREE.PointLight(0xffa060, 35, 26, 1.5); lounge.position.set(0, ly + 4, 0); dome.add(lounge);
{
  const steps = 24, rise = (-ly) / steps, run = 0.33, w = 1.6;
  for (const side of [-1, 1]) for (let k = 0; k < steps; k++) {
    const z = R + 1.0 + (steps - k) * run * 0.5, x = side * (2.2 + (k < steps / 2 ? 0 : 0));
    const st = tag(boxAt(x - w / 2, x + w / 2, ly + k * rise, ly + (k + 1) * rise, z - run, z, clay(0x2c2630)), 'inferred');
    dome.add(st);
  }
}

// ---------- the projector tower: star machine and light ring ----------
// Terrell's projector-tower section shows a sphere on a lattice mast, truss arms carrying the
// light rings, and the mast running on below the floor (a lift). Its four dimension strings are
// illegible, so every size here is a placeholder, proportioned after the 2020 virtual tour.
const rig = new THREE.Group(); dome.add(rig);
const rigMat = new THREE.MeshStandardMaterial({ color: 0x8c8c94, metalness: 0.9, roughness: 0.3 });
const RING_Y = 4.9, RING_R = 3.0, SPHERE_Y = 7.0;
rig.add(tag(boxAt(-0.18, 0.18, ly, RING_Y, -0.18, 0.18, rigMat), 'unknown'));
for (let k = 0; k < 8; k++) {
  const a = (k / 8) * Math.PI * 2;
  const arm = tag(boxAt(0, RING_R, -0.06, 0.06, -0.06, 0.06, rigMat), 'unknown');
  arm.position.y = RING_Y; arm.rotation.y = -a; rig.add(arm);
}
const ring = tag(new THREE.Mesh(new THREE.TorusGeometry(RING_R, 0.09, 10, 96), rigMat), 'unknown');
ring.rotation.x = Math.PI / 2; ring.position.y = RING_Y; rig.add(ring);
const fixtures = [];
for (let k = 0; k < 36; k++) {
  const a = (k / 36) * Math.PI * 2;
  const m = new THREE.MeshStandardMaterial({ color: 0x222222, metalness: 0.6, roughness: 0.4, emissive: 0xffffff, emissiveIntensity: 0 });
  const f = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.12, 0.32, 10), m);
  f.position.set(RING_R * Math.cos(a), RING_Y + 0.2, RING_R * Math.sin(a)); f.rotation.set(Math.sin(a) * 0.6, 0, -Math.cos(a) * 0.6);
  rig.add(f); fixtures.push({ m, a });
}
rig.add(tag(boxAt(-0.12, 0.12, RING_Y, SPHERE_Y - 0.6, -0.12, 0.12, rigMat), 'unknown'));
const starBall = tag(new THREE.Mesh(new THREE.SphereGeometry(0.65, 32, 20), new THREE.MeshStandardMaterial({ color: 0xb0b4c0, metalness: 1, roughness: 0.15, emissive: 0x6a7cff, emissiveIntensity: 0.15 })), 'unknown');
starBall.position.y = SPHERE_Y; rig.add(starBall);
for (let k = 0; k < 40; k++) {   // projector lenses
  const u = Math.acos(1 - 2 * ((k + 0.5) / 40)), v = k * 2.39996;
  const d = new THREE.Mesh(new THREE.SphereGeometry(0.05, 6, 4), new THREE.MeshBasicMaterial({ color: 0xfff4e0 }));
  d.position.set(0.66 * Math.sin(u) * Math.cos(v), SPHERE_Y + 0.66 * Math.cos(u), 0.66 * Math.sin(u) * Math.sin(v)); rig.add(d);
}
// moving beams from the ring: scenery, a picture of the show
const beams = [];
for (let k = 0; k < 8; k++) {
  const m = new THREE.MeshBasicMaterial({ color: [0xff4d9a, 0x5c8dff, 0xffb34d, 0x4dffd2][k % 4], transparent: true, opacity: 0.12, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
  const g = new THREE.ConeGeometry(0.9, 9, 24, 1, true); g.translate(0, -4.5, 0);
  const beam = new THREE.Mesh(g, m); const holder = new THREE.Group();
  const a = (k / 8) * Math.PI * 2; holder.position.set(RING_R * Math.cos(a), RING_Y, RING_R * Math.sin(a));
  holder.add(beam); rig.add(holder); beams.push({ holder, beam, m, a, k });
}

// ---------- the sound: zones only, no positions ----------
const zones = [];
{ // behind the dome skin, all round the dance floor (height and spacing unknown)
  const m = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0x8a5cff, emissiveIntensity: 0, transparent: true, opacity: 0.5, side: THREE.DoubleSide, depthWrite: false });
  const band = tag(new THREE.Mesh(new THREE.CylinderGeometry(R + 0.35, R + 0.35, 2.4, 96, 1, true), m), 'unknown');
  band.position.y = 1.7; band.castShadow = false; dome.add(band); zones.push({ m, kind: 'ring' });
  // four quadrants (documented format), drawn as four arcs that pulse in turn
  for (let q = 0; q < 4; q++) {
    const qm = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: [0xff4d9a, 0x5c8dff, 0xffb34d, 0x4dffd2][q], emissiveIntensity: 0, transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false });
    const arc = tag(new THREE.Mesh(new THREE.CylinderGeometry(R + 0.5, R + 0.5, 0.5, 32, 1, true, q * Math.PI / 2 + 0.05, Math.PI / 2 - 0.1), qm), 'unknown');
    arc.position.y = 3.3; arc.castShadow = false; dome.add(arc); zones.push({ m: qm, kind: 'quad', q });
  }
}
{ // bass along the base of the dome, built into the seating: a member's account and Lederer agree
  const m = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xff3060, emissiveIntensity: 0, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false });
  const ring = tag(new THREE.Mesh(new THREE.CylinderGeometry(D.flat_radius + 0.02, D.flat_radius + 0.02, 0.4, 96, 1, true), m), S.sound.bass_state);
  ring.position.y = 0.2; ring.castShadow = false; dome.add(ring); zones.push({ m, kind: 'bass' });
}
// "coffin" cabinets 12-14 ft long and 2 ft tall ringing the outside of the dome, facing in (Leslie;
// Metro Guys). The count and exact positions are unknown: 16 are drawn on the walkway ring.
{
  const C = S.sound.coffins, cm = new THREE.MeshStandardMaterial({ color: 0x141218, roughness: 0.6, emissive: 0x8a5cff, emissiveIntensity: 0 });
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * Math.PI * 2 + Math.PI / 16, r = R + 0.9;
    const c = tag(new THREE.Mesh(new THREE.BoxGeometry(0.6, C.height, C.length), cm), C.state);
    c.position.set(r * Math.cos(a), D.surround_y - D.y + C.height / 2, r * Math.sin(a)); c.rotation.y = -a;
    dome.add(c);
  }
  zones.push({ m: cm, kind: 'coffin' });
}
// tweeters on the structure around the star projector (Metro Guys; Lederer: arrays over the floor)
{
  const tm = new THREE.MeshStandardMaterial({ color: 0x202020, emissive: 0x88b4ff, emissiveIntensity: 0 });
  for (let k = 0; k < 6; k++) {
    const a = (k / 6) * Math.PI * 2, t = tag(new THREE.Mesh(new THREE.OctahedronGeometry(0.28), tm), S.sound.tweeter_state);
    t.position.set(1.4 * Math.cos(a), 5.9, 1.4 * Math.sin(a)); dome.add(t);
  }
  zones.push({ m: tm, kind: 'tweet' });
}
const domeLight = new THREE.PointLight(0x9a7cff, 30, 40, 1.3); domeLight.position.set(0, R * 0.7, 0); dome.add(domeLight);
const floorLight = new THREE.PointLight(0xff4d9a, 0, 30, 1.3); floorLight.position.set(0, 2.5, 0); dome.add(floorLight);

// ---------- the route in (inferred) ----------
const ex = X0 + (F.entry.x0 + F.entry.x1) / 2;
const routeCurve = new THREE.CatmullRomCurve3([
  [ex, 0.05, 2.0], [ex, 0.05, -6], [ex, 0.05, -F.lot_depth + 1], [Math.min(ex, D.cx + 5), -1.15, PIT0 + 3], [Math.min(ex, D.cx + 5), D.lounge_y + 0.05, PIT0 - 2],
  [D.cx + 2.2, D.lounge_y + 0.05, D.cz + R + 5.2], [D.cx + 2.2, D.y + 0.05, D.cz + R + 1.2], [D.cx + 1, D.y + 0.05, D.cz + D.flat_radius - 1], [D.cx, D.y + 0.05, D.cz + 2],
].map(p => new THREE.Vector3(...p)), false, 'centripetal', 0.2);
const dotMat = new THREE.MeshBasicMaterial({ color: 0xffa060, transparent: true, opacity: 0 });
const dots = new THREE.InstancedMesh(new THREE.SphereGeometry(0.07, 8, 6), dotMat, 110);
{ const m4 = new THREE.Matrix4(); for (let k = 0; k < 110; k++) { const q = routeCurve.getPointAt(k / 109); m4.makeTranslation(q.x, q.y + 0.08, q.z); dots.setMatrixAt(k, m4); } }
scene.add(dots);
const routeLamp = new THREE.PointLight(0xffa060, 0, 16, 1.5); scene.add(routeLamp);

// ---------- street and scenery (not evidence) ----------
const ground = new THREE.Mesh(new THREE.PlaneGeometry(600, 600), new THREE.MeshStandardMaterial({ color: 0x0c0d11, roughness: 0.5, metalness: 0.15 }));
ground.rotation.x = -Math.PI / 2; ground.position.y = -0.01; ground.receiveShadow = true; scene.add(ground);
scene.add(boxAt(-1, 120, 0, 0.15, 4.5, 0, clay(0x29292d, 0.8)));                // Second Ave pavement
scene.add(boxAt(-18, 0, 0, 0.15, 0, -140, clay(0x29292d, 0.8)));                 // East 6th Street pavement
function block(x0, x1, z0, z1, h, hex, seed, faceZ, faceX) {
  const g = new THREE.Group(); scenery.push(g);
  const b = boxAt(x0, x1, 0, h, z0, z1, clay(hex, 0.95)); b.castShadow = b.receiveShadow = true; g.add(b);
  const lit = new THREE.MeshStandardMaterial({ color: 0, emissive: 0xffc98a, emissiveIntensity: 0.55 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x0b0c10, roughness: 0.3 });
  let r = seed;
  for (let y = 4.2; y < h - 1.2; y += 3.3) {
    if (faceZ !== undefined) for (let x = Math.min(x0, x1) + 1; x < Math.max(x0, x1) - 1.4; x += 2.4) { r = (r * 9301 + 49297) % 233280; g.add(boxAt(x, x + 1.1, y, y + 1.7, faceZ, faceZ + 0.03 * Math.sign(faceZ - (z0 + z1) / 2), r / 233280 > 0.84 ? lit : dark)); }
    if (faceX !== undefined) for (let z = Math.min(z0, z1) + 1; z < Math.max(z0, z1) - 1.4; z += 2.4) { r = (r * 9301 + 49297) % 233280; g.add(boxAt(faceX, faceX + 0.03 * Math.sign(faceX - (x0 + x1) / 2), y, y + 1.7, z, z + 1.1, r / 233280 > 0.84 ? lit : dark)); }
  }
  scene.add(g);
}
block(0, X0 - 0.05, -0.02, -28, 20, 0x3a2f2a, 3, 0.0, 0.0);                   // corner building, six storeys (after the 1940 tax photo)
block(X0 + W + 0.05, X0 + W + 24, -0.02, -30, 21.5, 0x8d877c, 5, 0.0);         // white stone building to the north
block(X0 + W + 24.1, 110, -0.02, -30, 16, 0x332c2a, 9, 0.0);
block(-25, 110, 30, 50, 18, 0x2c2a2e, 11, 30);                                  // across Second Avenue
block(-80, -18, 0, -120, 22, 0x2a282c, 13, undefined, -18);                     // across East 6th Street
block(H.x1 + wallT + 0.1, 60, -30.5, -95, 14, 0x2c2a2e, 17);                    // behind, to the north

for (const x of [-4, 8, 30, 46]) {
  scene.add(boxAt(x - 0.06, x + 0.06, 0, 5.8, 3.9, 3.78, steel));
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 8), new THREE.MeshStandardMaterial({ emissive: 0xffc27a, emissiveIntensity: 4, color: 0 }));
  head.position.set(x, 5.8, 3.4); scene.add(head);
  const l = new THREE.PointLight(0xffb468, 12, 22, 1.7); l.position.set(x, 5.6, 3.4); scene.add(l);
}
const entryLight = new THREE.PointLight(0xffc07a, 7, 10, 1.8); entryLight.position.set(ex, 3, 1.8); scene.add(entryLight);
const facadeWash = new THREE.SpotLight(0xb08cff, 60, 40, 0.5, 0.6, 1.4); facadeWash.position.set(X0 + W / 2, 0.3, 6); facadeWash.target.position.set(X0 + W / 2, 14, 0); scene.add(facadeWash, facadeWash.target);

const people = [];
{
  const bodyG = new THREE.CapsuleGeometry(0.2, 1.0, 4, 8), headG = new THREE.SphereGeometry(0.13, 10, 8);
  let r = 5;
  for (let k = 0; k < 16; k++) {
    r = (r * 9301 + 49297) % 233280; const u = r / 233280;
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(u, 0.15, 0.1 + 0.1 * u), roughness: 0.8 });
    const p = new THREE.Group();
    const body = new THREE.Mesh(bodyG, mat); body.position.y = 0.85 + 0.12 * u; body.castShadow = true;
    const head = new THREE.Mesh(headG, mat); head.position.y = 1.62 + 0.12 * u;
    p.add(body, head);
    p.position.set(X0 + W + 0.6 + k * 0.62, 0.15, 1.2 + (u - 0.5) * 0.6); p.userData.phase = u * 6.28;
    scene.add(p); people.push(p);
  }
}

scene.add(new THREE.HemisphereLight(0x4a5a88, 0x0a0a0c, 0.9));
const cutLight = new THREE.DirectionalLight(0xc8d2ff, 0); cutLight.position.set(40, 80, 0); scene.add(cutLight);
const moon = new THREE.DirectionalLight(0x9fb4ff, 0.6);
moon.position.set(60, 80, 60); moon.target.position.set(15, 0, -40); moon.castShadow = true;
moon.shadow.mapSize.set(2048, 2048);
Object.assign(moon.shadow.camera, { left: -90, right: 90, top: 90, bottom: -90, near: 1, far: 300 });
scene.add(moon, moon.target);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.8, 0.55, 0.7);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// ---------- camera ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const mid = X0 + W / 2;
const keys = [
  { t: 0.0, p: V(mid - 9, 1.7, 27), l: V(mid, 10, 0) },
  { t: 1.0, p: V(mid + 1.5, 1.7, 8.5), l: V(ex, 3.4, 0) },
  { t: 2.0, p: V(ex, 1.7, 3.0), l: V(ex, 1.8, -6) },
  { t: 2.3, p: V(ex, 1.7, -F.lot_depth + 3), l: V(D.cx, D.y + 2, D.cz) },
  { t: 2.6, p: V(D.cx + 7, D.lounge_y + 1.7, D.cz + R + 8), l: V(D.cx, D.y + 3, D.cz) },
  { t: 2.82, p: V(D.cx + 2.2, D.y + 1.0, D.cz + R + 2.5), l: V(D.cx, D.y + 3, D.cz) },
  { t: 3.0, p: V(D.cx + 6.5, D.y + 1.7, D.cz + 6.5), l: V(D.cx - 1, D.y + 5.8, D.cz - 1) },
  { t: 4.0, p: V(52, 40, -2), l: V(14, 6, -56) },
];
for (const [t, hold] of [[0, 0.3], [1, 0.25], [2, 0.15], [3, 0.4]]) {
  const k = keys.findIndex(q => q.t === t);
  keys.splice(k + 1, 0, { t: t + hold, p: keys[k].p.clone(), l: keys[k].l.clone() });
}
const ease = u => u * u * (3 - 2 * u);
function cameraAt(s) {
  let i = keys.length - 2;
  for (let k = 0; k < keys.length - 1; k++) if (s <= keys[k + 1].t) { i = k; break; }
  const a = keys[i], b = keys[i + 1], u = ease(THREE.MathUtils.clamp((s - a.t) / (b.t - a.t), 0, 1));
  camera.position.lerpVectors(a.p, b.p, u);
  camera.lookAt(new THREE.Vector3().lerpVectors(a.l, b.l, u));
}
let progress = 0, target = 0;
function onScroll() { const max = document.documentElement.scrollHeight - innerHeight; target = max > 0 ? (scrollY / max) * 4 : 0; }
addEventListener('scroll', onScroll, { passive: true });
window.arrival = { go(s) { target = progress = s; removeEventListener('scroll', onScroll); } };
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); composer.setSize(w, h); bloom.setSize(w, h);
  camera.aspect = w / h; camera.fov = w < h ? 62 : 50; camera.updateProjectionMatrix(); onScroll();
}
addEventListener('resize', resize); resize();

const btn = document.getElementById('evidence');
let showEvidence = false;
btn.addEventListener('click', () => {
  showEvidence = !showEvidence;
  btn.setAttribute('aria-pressed', String(showEvidence));
  document.getElementById('legend').hidden = !showEvidence;
  for (const m of evidence) {
    const mat = m.material;
    if (!mat.userData.base) mat.userData.base = { c: mat.color.getHex(), e: mat.emissive ? mat.emissive.getHex() : 0, ei: mat.emissiveIntensity };
    const s = STATE[m.userData.state] ?? STATE.unknown;
    if (showEvidence) { mat.color.setHex(s); if (mat.emissive) { mat.emissive.setHex(s); mat.emissiveIntensity = 0.15; } }
    else { mat.color.setHex(mat.userData.base.c); if (mat.emissive) { mat.emissive.setHex(mat.userData.base.e); mat.emissiveIntensity = mat.userData.base.ei; } }
  }
});

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const t0 = performance.now();
function frame() {
  const time = (performance.now() - t0) / 1000;
  progress += (target - progress) * (reduce ? 1 : 0.08);
  cameraAt(progress);
  const goingIn = THREE.MathUtils.smoothstep(progress, 1.7, 2.3);
  const cut = THREE.MathUtils.smoothstep(progress, 3.45, 3.95);
  for (const m of fades) { m.opacity = 1 - 0.93 * goingIn + 0.1 * cut; m.depthWrite = goingIn < 0.5; }
  outline.material.opacity = 0.1 * goingIn + 0.9 * cut;
  dotMat.opacity = Math.max(goingIn, cut) * 0.95;
  for (const g of scenery) g.visible = goingIn < 0.6;
  cutLight.intensity = 3 * cut;
  const rp = routeCurve.getPointAt(THREE.MathUtils.clamp(progress - 2, 0, 1));
  routeLamp.position.set(rp.x, rp.y + 2, rp.z);
  routeLamp.intensity = 40 * goingIn * (1 - THREE.MathUtils.smoothstep(progress, 2.8, 3.0));

  // a picture of a beat, not a sound claim: 124 BPM, the four quadrants in turn
  const beat = (time * 124 / 60) % 1, bar = Math.floor(time * 124 / 60) % 4;
  const kick = Math.exp(-beat * 6);
  if (!showEvidence) {
    for (const z of zones) z.m.emissiveIntensity = z.kind === 'ring' ? 0.35 + 0.35 * kick : z.kind === 'bass' ? 1.8 * kick : z.kind === 'coffin' ? 0.3 + 0.9 * kick : z.kind === 'tweet' ? 2.5 * Math.exp(-((beat + 0.5) % 1) * 9) : (z.q === bar ? 2.2 : 0.25) * (0.5 + 0.5 * kick);
    for (const m of window.__lofts || []) m.emissiveIntensity = 0.06 + 0.04 * Math.sin(time * 9);
    bayGlass.emissiveIntensity = 0.6 + 0.4 * kick;
    domeLight.color.setHex(0x9a7cff); domeLight.intensity = 25 + 25 * kick; floorLight.intensity = 30 * kick; bloom.strength = 0.8;
  } else {
    domeLight.color.setHex(0xffffff); domeLight.intensity = 14; floorLight.intensity = 0; bloom.strength = 0.25;
  }
  for (const f of fixtures) f.m.emissiveIntensity = showEvidence ? 0 : (Math.sin(f.a * 4 + time * 3) > 0.3 ? 2.5 : 0.2) * (0.4 + 0.6 * kick);
  for (const b of beams) {
    b.m.opacity = showEvidence ? 0 : 0.1 + 0.08 * kick;
    const sw = reduce ? 0 : time * 0.6 + b.k;
    b.holder.rotation.set(Math.PI + 0.9 * Math.sin(sw) * 0.8 + 0.5, -b.a + Math.sin(sw * 0.7) * 0.6, 0);
  }
  rig.rotation.y = reduce ? 0 : time * 0.05;
  starMat.opacity = showEvidence ? 0.15 : 0.75 + 0.2 * Math.sin(time * 0.7);
  dome.children.forEach(c => { if (c.isPoints) c.rotation.y = reduce ? 0 : time * 0.01; });
  for (const p of people) p.rotation.z = reduce ? 0 : Math.sin(time * 1.3 + p.userData.phase) * 0.03;
  composer.render();
  requestAnimationFrame(frame);
}
frame();
