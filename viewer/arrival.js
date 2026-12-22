// Arrival: King Street at night, the queue, the door, the route up and the main room.
// Scroll drives the camera. Geometry comes from building.json (tools/building.py) and
// model.json (tools/build.py); nothing here adds a measurement. Context buildings,
// figures, lamps and light are scenery, not evidence.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const [B, M] = await Promise.all([
  fetch('building.json').then(r => r.json()),
  fetch('model.json').then(r => r.json()),
]);

const STATE = { documented: 0xecebe4, corroborated: 0x9fb8dc, inferred: 0xe08a4a, unknown: 0x7a7a7a };
const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x070912);
scene.fog = new THREE.FogExp2(0x070912, 0.012);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 600);

const Wd = B.lot.width, D = B.lot.depth, T = B.wall, ROOF = B.roof, SF = B.second_floor;
const evidence = [];   // meshes that can show their evidence state
const fades = [];      // massing materials faded as the camera goes in

function clay(hex = 0xb9ab98, rough = 0.92) {
  return new THREE.MeshStandardMaterial({ color: hex, roughness: rough, metalness: 0 });
}
function tag(mesh, state) {
  mesh.userData.state = state;
  evidence.push(mesh);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}
function boxAt(x0, x1, y0, y1, z0, z1, mat) {
  const g = new THREE.BoxGeometry(Math.abs(x1 - x0), Math.abs(y1 - y0), Math.abs(z1 - z0));
  const m = new THREE.Mesh(g, mat);
  m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  return m;
}

// ---------- the street front ----------
const wallMat = clay(0xb79f86);
for (const p of B.parts) {
  if (p.kind === 'box') {
    const [x0, x1, y0, y1] = p.box;
    const s = new THREE.Shape([new THREE.Vector2(x0, y0), new THREE.Vector2(x1, y0), new THREE.Vector2(x1, y1), new THREE.Vector2(x0, y1)]);
    for (const o of B.openings) {
      const [a, b, z0, z1] = o.box;
      s.holes.push(new THREE.Path([new THREE.Vector2(a, z0), new THREE.Vector2(a, z1), new THREE.Vector2(b, z1), new THREE.Vector2(b, z0)]));
    }
    const g = new THREE.ExtrudeGeometry(s, { depth: T, bevelEnabled: false });
    g.translate(0, 0, -T);
    scene.add(tag(new THREE.Mesh(g, wallMat.clone()), p.state));
  } else if (p.kind === 'outline') {
    const s = new THREE.Shape(p.pts.map(([x, y]) => new THREE.Vector2(x, y)));
    const g = new THREE.ExtrudeGeometry(s, { depth: T, bevelEnabled: false });
    g.translate(0, 0, -T);
    scene.add(tag(new THREE.Mesh(g, clay(0xa8927b)), p.state));
  } else if (p.kind === 'pier') {
    const [a, b, y0, y1] = p.box;
    scene.add(tag(boxAt(a, b, y0, y1, 0.18, -T, clay(0xa48a72)), p.state));
  } else if (p.kind === 'panel') {
    const [a, b, y0, y1] = p.box;
    scene.add(tag(boxAt(a, b, y0, y1, 0.08, 0, clay(0xc3ad94)), p.state));
  }
}

// openings: glass with steel bars; the street door open and lit
const glassUp = new THREE.MeshStandardMaterial({ color: 0x0c0e14, roughness: 0.2, metalness: 0.6, emissive: 0x2a1030, emissiveIntensity: 1 });
const glassDown = new THREE.MeshStandardMaterial({ color: 0x0b0c10, roughness: 0.25, metalness: 0.5, emissive: 0x120c08, emissiveIntensity: 1 });
const steel = new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.6 });
const glow = new THREE.MeshStandardMaterial({ color: 0xffd9a0, emissive: 0xffb866, emissiveIntensity: 2.2 });
let doorCentre = new THREE.Vector3();
for (const o of B.openings) {
  const [a, b, y0, y1] = o.box;
  const upper = y0 > SF;
  if (o.id === 'street-door' || o.id === 'street-door-transom') {
    scene.add(tag(boxAt(a, b, y0, y1, -T * 0.7, -T * 0.75, glow.clone()), o.state));
    if (o.id === 'street-door') doorCentre.set((a + b) / 2, 0, 0);
    continue;
  }
  if (o.kind === 'door') {
    scene.add(tag(boxAt(a, b, y0, y1, -T * 0.5, -T * 0.55, new THREE.MeshStandardMaterial({ color: 0x15161a, roughness: 0.5, metalness: 0.4 })), o.state));
    continue;
  }
  scene.add(tag(boxAt(a, b, y0, y1, -T * 0.6, -T * 0.62, (upper ? glassUp : glassDown)), o.state));
  const nx = Math.max(2, Math.round((b - a) / 1.0)), ny = Math.max(2, Math.round((y1 - y0) / 0.9));
  for (let k = 1; k < nx; k++) { const x = a + (b - a) * k / nx; scene.add(boxAt(x - 0.025, x + 0.025, y0, y1, -T * 0.55, -T * 0.6, steel)); }
  for (let k = 1; k < ny; k++) { const y = y0 + (y1 - y0) * k / ny; scene.add(boxAt(a, b, y - 0.025, y + 0.025, -T * 0.55, -T * 0.6, steel)); }
}

// ---------- the rest of the building, faded as we go in ----------
const massMat = clay(0x8f7f6e);
massMat.transparent = true;
fades.push(massMat);
const mass = tag(boxAt(0, Wd, 0, ROOF, -T, -D, massMat), 'inferred');
scene.add(mass);
const massEdges = new THREE.LineSegments(new THREE.EdgesGeometry(mass.geometry), new THREE.LineBasicMaterial({ color: STATE.inferred, transparent: true, opacity: 0 }));
massEdges.position.copy(mass.position);
scene.add(massEdges);
const slabMat = clay(0x6f6458); slabMat.transparent = true; fades.push(slabMat);
scene.add(tag(boxAt(0.2, Wd - 0.2, SF - 0.3, SF, -T - 0.2, -D + 0.2, slabMat), 'inferred'));

// ---------- the main room (placeholder position) ----------
const [RW, RH, RL] = M.room.box_m;
const cx = B.room.centre_x, cz = -B.room.centre_depth;
const room = new THREE.Group();
room.position.set(cx, SF, cz);
scene.add(room);
const shell = tag(new THREE.Mesh(new THREE.BoxGeometry(RW, RH, RL),
  new THREE.MeshStandardMaterial({ color: 0x2c2834, roughness: 0.9, side: THREE.BackSide })), M.room.height.state);
shell.position.y = RH / 2; shell.castShadow = false;
room.add(shell);
const floor = tag(new THREE.Mesh(new THREE.PlaneGeometry(RW, RL), new THREE.MeshStandardMaterial({ color: 0x2a2530, roughness: 0.35, metalness: 0.2 })), 'documented');
floor.rotation.x = -Math.PI / 2; floor.position.y = 0.01;
room.add(floor);
for (const f of M.features) {
  const s = new THREE.Shape(f.outline_m.map(([x, z]) => new THREE.Vector2(x, -z)));
  const g = new THREE.ExtrudeGeometry(s, { depth: f.height.si.value, bevelEnabled: false });
  g.rotateX(-Math.PI / 2);
  room.add(tag(new THREE.Mesh(g, clay(0x3a3440)), f.height.state));
}
const pulsing = [];
for (const i of M.instances) {
  const [w, h, d] = i.size;
  const g = new THREE.Group();
  g.position.set(...i.position);
  g.rotation.y = -THREE.MathUtils.degToRad(i.rot_deg || 0);
  room.add(g);
  if (i.equipment === 'tweeter-array') {
    const m = tag(new THREE.Mesh(new THREE.OctahedronGeometry(w * 0.45), new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0x88b4ff, emissiveIntensity: 0 })), i.state);
    g.add(m); pulsing.push({ m, kind: 'tweet' });
    continue;
  }
  const mat = new THREE.MeshStandardMaterial({ color: 0x1d1c20, roughness: 0.6, emissive: 0xff2f6a, emissiveIntensity: 0 });
  const m = tag(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat), i.state);
  m.position.y = h / 2;
  g.add(m);
  if (i.equipment === 'levan' || i.equipment === 'ultima') pulsing.push({ m, kind: 'bass' });
}
const roomLight = new THREE.PointLight(0xff3d8a, 30, 60, 1.2);
roomLight.position.set(0, RH - 1, 0);
room.add(roomLight);
const roomLight2 = new THREE.PointLight(0x4a7dff, 20, 60, 1.2);
roomLight2.position.set(0, RH - 1.5, -RL / 4);
room.add(roomLight2);

// ---------- the route in (inferred) ----------
const route = [
  [doorCentre.x, 0.05, 1.2], [doorCentre.x, 0.05, -3], [Wd - 2.2, 0.05, -6],
  [Wd - 2.2, SF + 0.05, -26], [cx + RW / 2 - 2, SF + 0.05, cz + RL / 2 + 1], [cx, SF + 0.05, cz + RL / 2 - 1],
].map(p => new THREE.Vector3(...p));
const routeCurve = new THREE.CatmullRomCurve3(route, false, 'centripetal', 0.2);
const routeLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints(routeCurve.getPoints(120)),
  new THREE.LineDashedMaterial({ color: STATE.inferred, dashSize: 0.5, gapSize: 0.35, transparent: true, opacity: 0 }));
routeLine.computeLineDistances();
scene.add(routeLine);
const dotMat = new THREE.MeshBasicMaterial({ color: 0xffa060, transparent: true, opacity: 0 });
const dots = new THREE.InstancedMesh(new THREE.SphereGeometry(0.07, 8, 6), dotMat, 90);
{ const m4 = new THREE.Matrix4(); for (let k = 0; k < 90; k++) { const q = routeCurve.getPointAt(k / 89); m4.makeTranslation(q.x, q.y + 0.08, q.z); dots.setMatrixAt(k, m4); } }
scene.add(dots);
const routeLamp = new THREE.PointLight(0xffa060, 0, 16, 1.5);
scene.add(routeLamp);

// ---------- street and scenery (not evidence) ----------
const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: 0x0d0e12, roughness: 0.55, metalness: 0.15 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
scene.add(ground);
const walk = boxAt(-60, Wd + 60, 0, 0.15, 3.6, 0, clay(0x2a2a2e, 0.8)); walk.receiveShadow = true; scene.add(walk);
const walk2 = boxAt(-60, Wd + 60, 0, 0.15, 15.5, 12.2, clay(0x2a2a2e, 0.8)); walk2.receiveShadow = true; scene.add(walk2);

const across = [];
function block(x0, x1, z0, z1, h, seed) {
  const g = new THREE.Group();
  across.push(g);
  const b = boxAt(x0, x1, 0, h, z0, z1, clay(0x2c2b2e, 0.95));
  b.castShadow = b.receiveShadow = true;
  g.add(b);
  const lit = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xffc98a, emissiveIntensity: 0.55 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x0b0c10, roughness: 0.3 });
  const face = z0 > z1 ? z0 + 0.02 : z0 - 0.02;   // window face toward King Street
  let r = seed;
  for (let y = 4; y < h - 1.5; y += 3.6) {
    for (let x = x0 + 1.2; x < x1 - 1.6; x += 2.6) {
      r = (r * 9301 + 49297) % 233280;
      g.add(boxAt(x, x + 1.4, y, y + 1.8, face, face + (z0 > z1 ? 0.02 : -0.02), r / 233280 > 0.86 ? lit : dark));
    }
  }
  scene.add(g);
}
block(-24, -0.05, -0.05, -30, 27, 3);          // left neighbour (scenery)
block(Wd + 0.05, Wd + 26, -0.05, -30, 31, 7);  // right neighbour (scenery)
block(-40, 10, 15.6, 40, 22, 11);                // across King Street
block(12, 45, 15.6, 40, 34, 17);
block(47, 80, 15.6, 40, 16, 23);

// lamps
for (const x of [4, 19, 36]) {
  const pole = boxAt(x - 0.06, x + 0.06, 0, 5.6, 3.1, 2.98, steel); scene.add(pole);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 8), new THREE.MeshStandardMaterial({ emissive: 0xffc27a, emissiveIntensity: 4, color: 0 }));
  head.position.set(x, 5.6, 2.6); scene.add(head);
  const l = new THREE.PointLight(0xffb468, 11, 20, 1.7); l.position.set(x, 5.4, 2.6); scene.add(l);
}
const doorLight = new THREE.PointLight(0xffc07a, 10, 9, 1.8);
doorLight.position.set(doorCentre.x, 2.6, 1.2); scene.add(doorLight);

// the queue: simple figures along the front to the door (scenery after Bernstein 1979)
const people = [];
const bodyG = new THREE.CapsuleGeometry(0.2, 1.0, 4, 8), headG = new THREE.SphereGeometry(0.13, 10, 8);
let r = 5;
for (let x = 6; x < doorCentre.x - 0.8; x += 0.62) {
  r = (r * 9301 + 49297) % 233280; const k = r / 233280;
  const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(k, 0.18, 0.1 + 0.1 * k), roughness: 0.8 });
  const p = new THREE.Group();
  const body = new THREE.Mesh(bodyG, mat); body.position.y = 0.85 + 0.12 * k; body.castShadow = true;
  const head = new THREE.Mesh(headG, mat); head.position.y = 1.62 + 0.12 * k;
  p.add(body, head);
  p.position.set(x + (k - 0.5) * 0.25, 0.15, 1.1 + (k - 0.5) * 0.7);
  p.userData.phase = k * 6.28;
  scene.add(p); people.push(p);
}

// sign over the street: text after Bernstein's 1979 photograph; position approximate
{
  const c = document.createElement('canvas'); c.width = 512; c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#0a0a0a'; g.fillRect(0, 0, 512, 256);
  g.fillStyle = '#ffe9d0'; g.font = 'bold 54px Helvetica, Arial'; g.textAlign = 'center';
  g.fillText('PARADISE', 256, 110); g.fillText('GARAGE', 256, 176);
  g.font = '24px Helvetica, Arial'; g.fillText('84 KING STREET', 256, 224);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const sign = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.1, 2.2),
    [steel, steel, steel, steel, new THREE.MeshStandardMaterial({ map: tex, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.9 }), new THREE.MeshStandardMaterial({ map: tex, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.9 })]);
  sign.rotation.y = Math.PI / 2;
  sign.position.set(B.parts.find(p => p.id === 'pier-3').box[0], 5.4, 1.3);
  scene.add(sign);
}

// light
scene.add(new THREE.HemisphereLight(0x4a5a88, 0x0a0a0c, 0.9));
const moon = new THREE.DirectionalLight(0x9fb4ff, 0.7);
moon.position.set(-30, 60, 40); moon.target.position.set(15, 0, -20);
moon.castShadow = true;
moon.shadow.mapSize.set(2048, 2048);
Object.assign(moon.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 200 });
scene.add(moon, moon.target);

// ---------- post ----------
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.75, 0.55, 0.72);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// ---------- camera path: keyframes at scroll stops 0..4 ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const keys = [
  { t: 0.0, p: V(-1.5, 1.7, 11.5), l: V(Wd * 0.55, 4.6, 0) },
  { t: 1.0, p: V(doorCentre.x - 9, 1.75, 6.5), l: V(doorCentre.x, 2.2, 0) },
  { t: 2.0, p: V(doorCentre.x, 1.7, 3.2), l: V(doorCentre.x, 1.7, -3) },
  { t: 2.45, p: V(doorCentre.x - 0.6, 1.8, -4), l: V(Wd - 2.2, SF * 0.6, -18) },
  { t: 2.75, p: V(Wd - 2.4, SF + 1.8, -24), l: V(cx + 4, SF + 1.6, cz + RL / 2) },
  { t: 3.0, p: V(cx + 1.5, SF + 1.7, cz - RL / 2 + 3.5), l: V(cx, SF + 2.2, cz + RL / 2) },
  { t: 4.0, p: V(Wd + 30, 58, 32), l: V(Wd / 2, 2, -30) },
];
// hold each scroll stop for a while so the camera settles on it
for (const [t, hold] of [[0, 0.3], [1, 0.25], [2, 0.15], [3, 0.4]]) {
  const k = keys.findIndex(q => q.t === t);
  keys.splice(k + 1, 0, { t: t + hold, p: keys[k].p.clone(), l: keys[k].l.clone() });
}
const ease = u => u * u * (3 - 2 * u);
function cameraAt(s) {
  let i = keys.length - 2;
  for (let k = 0; k < keys.length - 1; k++) if (s <= keys[k + 1].t) { i = k; break; }
  const a = keys[i], b = keys[i + 1];
  const u = ease(THREE.MathUtils.clamp((s - a.t) / (b.t - a.t), 0, 1));
  camera.position.lerpVectors(a.p, b.p, u);
  const look = new THREE.Vector3().lerpVectors(a.l, b.l, u);
  camera.lookAt(look);
}

let progress = 0, target = 0;
function onScroll() {
  const max = document.documentElement.scrollHeight - innerHeight;
  target = max > 0 ? (scrollY / max) * 4 : 0;
}
addEventListener('scroll', onScroll, { passive: true });
// for screenshots and tests: jump to a stop (0-4) without scrolling
window.arrival = { go(s) { target = progress = s; removeEventListener('scroll', onScroll); } };

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  composer.setSize(w, h);
  bloom.setSize(w, h);
  camera.aspect = w / h;
  camera.fov = w < h ? 62 : 50;
  camera.updateProjectionMatrix();
  onScroll();
}
addEventListener('resize', resize);
resize();

// evidence colours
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
    if (showEvidence) { mat.color.setHex(s); if (mat.emissive) { mat.emissive.setHex(s); mat.emissiveIntensity = 0.12; } }
    else { mat.color.setHex(mat.userData.base.c); if (mat.emissive) { mat.emissive.setHex(mat.userData.base.e); mat.emissiveIntensity = mat.userData.base.ei; } }
  }
});

// ---------- loop ----------
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const t0 = performance.now();
function frame() {
  const time = (performance.now() - t0) / 1000;
  progress += (target - progress) * (reduce ? 1 : 0.08);
  cameraAt(progress);

  // going in: fade the massing, show the route
  const inside = THREE.MathUtils.smoothstep(progress, 1.7, 2.3);
  const cut = THREE.MathUtils.smoothstep(progress, 3.45, 3.95);
  for (const m of fades) m.opacity = 1 - 0.9 * inside + 0.05 * cut;
  mass.material.depthWrite = inside < 0.5;
  routeLine.material.opacity = Math.max(inside, cut) * 0.95;
  for (const g of across) g.visible = cut < 0.3;

  // a picture of a beat, not a sound claim: 120 BPM
  const beat = (time * 2) % 1;
  const kick = Math.exp(-beat * 6);
  const off = Math.exp(-((beat + 0.5) % 1) * 9);
  if (!showEvidence) {
    for (const p of pulsing) p.m.material.emissiveIntensity = p.kind === 'bass' ? 0.9 * kick : 2.5 * off;
    glassUp.emissiveIntensity = 0.7 + 0.5 * kick;
  }
  if (showEvidence) {
    // plain white light so the evidence colours read true
    roomLight.color.setHex(0xffffff); roomLight.intensity = 9; roomLight2.intensity = 0; bloom.strength = 0.25;
  } else {
    roomLight.color.setHex(0xff3d8a); roomLight.intensity = 40 + 70 * kick; roomLight2.intensity = 30 + 60 * off; bloom.strength = 0.75;
  }
  dotMat.opacity = routeLine.material.opacity;
  massEdges.material.opacity = 0.15 * inside + 0.75 * cut;
  const rp = routeCurve.getPointAt(THREE.MathUtils.clamp((progress - 2) / 1, 0, 1));
  routeLamp.position.set(rp.x, rp.y + 2, rp.z); routeLamp.intensity = 40 * inside * (1 - THREE.MathUtils.smoothstep(progress, 2.8, 3.0));
  for (const p of people) p.rotation.z = reduce ? 0 : Math.sin(time * 1.3 + p.userData.phase) * 0.03;

  composer.render();
  requestAnimationFrame(frame);
}
frame();
