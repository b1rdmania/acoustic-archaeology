import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { makeNight } from './night.js';

const M = await (await fetch('model.json', { cache: 'no-cache' })).json();
const AC = await (await fetch('acoustics.json', { cache: 'no-cache' })).json();

const STATE_HEX = { documented: 0xecebe4, corroborated: 0x9fb8dc, inferred: 0xe08a4a, unknown: 0x7a7a7a };
const INK = 0xecebe4;
const eqById = Object.fromEntries(M.equipment.map(e => [e.id, e]));
const srcById = Object.fromEntries(M.sources.map(s => [s.id, s]));
const [W, H, L] = M.room.box_m;

// ---------- text helpers ----------
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = n => (Math.abs(n) >= 100 ? n.toLocaleString('en-GB', { maximumFractionDigits: 1 }) : +n.toFixed(2)).toString();
const UNIT = { ft2: 'sq ft', ft3: 'cu ft', m2: 'm²', m3: 'm³', count: '' };
const u = x => (x in UNIT ? UNIT[x] : x);
const label = k => k.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
const locText = l => !l ? '' : l.startsWith('fig') ? `Fig. ${l.slice(3)}` : /^p\d/.test(l) ? `p. ${l.slice(1)}` : l === 'block' ? 'block diagram' : l;
const badge = st => `<span class="badge s-${st}">${st}</span>`;
const refs = rs => (rs || []).map(r => {
  const s = srcById[r.source];
  const loc = locText(r.loc);
  return `<a class="ref" href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.short)}${loc ? ', ' + loc : ''}</a>`;
}).join(' · ');

function valueText(p) {
  if (p.value === null || p.value === undefined) {
    return p.si ? `<span class="num">—</span> <span class="note">Drawn as a ${fmt(p.si.value)} ${u(p.si.unit)} placeholder.</span>` : '—';
  }
  if (typeof p.value === 'number') {
    let t = `<span class="num">${fmt(p.value)} ${u(p.unit)}</span>`;
    if (p.si && p.si.unit !== p.unit) t += ` <span class="num ref">= ${fmt(p.si.value)} ${u(p.si.unit)}</span>`;
    return t;
  }
  return esc(p.value);
}
const paramRow = (k, p) => `<tr><th>${esc(label(k))}</th><td>${badge(p.state)}${valueText(p)}
  ${p.note ? `<span class="note">${esc(p.note)}</span>` : ''}${p.refs ? `<span class="note">${refs(p.refs)}</span>` : ''}</td></tr>`;

// ---------- scene ----------
const canvas = document.getElementById('c');
const stageEl = document.getElementById('stage');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x0f0f0f);
const scene = new THREE.Scene();

const persp = new THREE.PerspectiveCamera(40, 1, 0.1, 500);
persp.position.set(W * 1.45, 24, L * 1.2);
const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
ortho.position.set(0, 60, 0);
ortho.up.set(0, 0, -1);
ortho.lookAt(0, 0, 0);

const orbit = new OrbitControls(persp, canvas);
orbit.target.set(0, 1, 0);
orbit.maxPolarAngle = Math.PI * 0.495;
orbit.enableDamping = true;
const pan = new OrbitControls(ortho, canvas);
pan.enableRotate = false;
pan.screenSpacePanning = true;
pan.enabled = false;
let camera = persp;
const walkCam = new THREE.PerspectiveCamera(70, 1, 0.05, 200);
const walk = { yaw: 0, pitch: 0, keys: new Set() };
walkCam.position.set(0, 1.6, L / 2 - 4);

const layers = { volumes: [], labels: [], unidentified: [] };
const line = (pts, color, opacity = 1) => {
  const g = new THREE.BufferGeometry().setFromPoints(pts.map(p => new THREE.Vector3(...p)));
  return new THREE.Line(g, new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity }));
};

function textSprite(text, { size = 0.6, color = '#ecebe4', weight = 700 } = {}) {
  const c = document.createElement('canvas');
  const ctx = c.getContext('2d');
  const font = `${weight} 64px "Helvetica Neue", Helvetica, Arial, sans-serif`;
  ctx.font = font;
  const w = Math.ceil(ctx.measureText(text).width) + 16;
  c.width = w; c.height = 84;
  ctx.font = font; ctx.fillStyle = color; ctx.textBaseline = 'middle';
  ctx.fillText(text, 8, 44);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
  s.scale.set(size * w / 84, size, 1);
  s.renderOrder = 10;
  return s;
}

// floor + 1 m grid
const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, L), new THREE.MeshBasicMaterial({ color: 0x161616 }));
floor.rotation.x = -Math.PI / 2;
scene.add(floor);
const grid = [];
for (let x = Math.ceil(-W / 2); x <= W / 2; x++) grid.push(new THREE.Vector3(x, 0.005, -L / 2), new THREE.Vector3(x, 0.005, L / 2));
for (let z = Math.ceil(-L / 2); z <= L / 2; z++) grid.push(new THREE.Vector3(-W / 2, 0.005, z), new THREE.Vector3(W / 2, 0.005, z));
scene.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(grid),
  new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.05 })));

// room box (dimensions documented, Fig. 7)
const roomEdges = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(W, H, L)),
  new THREE.LineBasicMaterial({ color: STATE_HEX.documented, transparent: true, opacity: 0.55 }));
roomEdges.position.y = H / 2;
scene.add(roomEdges);

// sub-bass field (tools/acoustics.py): mean-square pressure at ear height, half-dB steps
const SF = AC.sub_field;
const heatTex = new THREE.DataTexture(new Uint8Array(SF.grid.nx * SF.grid.nz * 4), SF.grid.nx, SF.grid.nz);
heatTex.magFilter = THREE.LinearFilter; heatTex.colorSpace = THREE.SRGBColorSpace;
const heat = new THREE.Mesh(new THREE.PlaneGeometry(SF.grid.nx * SF.grid.step_m, SF.grid.nz * SF.grid.step_m),
  new THREE.MeshBasicMaterial({ map: heatTex, transparent: true, opacity: 0.9, depthWrite: false }));
heat.rotation.x = -Math.PI / 2; heat.position.y = 0.008; heat.visible = false;
scene.add(heat);
const HEAT_LO = -18, HEAT_HI = 12;
const RAMP = [[15, 15, 15], [70, 28, 20], [190, 80, 40], [235, 160, 90], [245, 240, 225]];
function rampAt(t) {
  t = Math.min(1, Math.max(0, t)) * (RAMP.length - 1);
  const i = Math.min(RAMP.length - 2, Math.floor(t)), f = t - i;
  return RAMP[i].map((c, k) => Math.round(c + (RAMP[i + 1][k] - c) * f));
}
const heatState = { fi: SF.freqs_hz.indexOf(40), reversed: 'all' };
function paintHeat() {
  const src = SF.maps_half_db[heatState.reversed][heatState.fi];
  const { nx, nz } = SF.grid, d = heatTex.image.data;
  for (let r = 0; r < nz; r++) for (let c = 0; c < nx; c++) {
    const [R, G, B] = rampAt((src[r * nx + c] / 2 - HEAT_LO) / (HEAT_HI - HEAT_LO));
    const o = ((nz - 1 - r) * nx + c) * 4;
    d[o] = R; d[o + 1] = G; d[o + 2] = B; d[o + 3] = 255;
  }
  heatTex.needsUpdate = true;
}
paintHeat();

const dimLabel = (t, pos) => { const s = textSprite(t, { size: 0.55, color: '#9a9a9a', weight: 400 }); s.position.set(...pos); scene.add(s); layers.labels.push(s); };
dimLabel(`${fmt(W)} m · 59 ft`, [0, 0.05, L / 2 + 1.1]);
dimLabel(`${fmt(L)} m · 84.2 ft`, [W / 2 + 2.6, 0.05, 0]);
dimLabel(`${fmt(H)} m · 16.5 ft`, [-W / 2 - 2.3, H / 2, -L / 2]);

// 5 m scale bar
const sb = [W / 2 - 5, 0.02, L / 2 + 2.4];
scene.add(line([sb, [sb[0] + 5, sb[1], sb[2]]], INK));
for (const dx of [0, 5]) scene.add(line([[sb[0] + dx, 0.02, sb[2] - 0.25], [sb[0] + dx, 0.02, sb[2] + 0.25]], INK));
{ const s = textSprite('5 m', { size: 0.5, weight: 400 }); s.position.set(sb[0] + 2.5, 0.02, sb[2] + 0.8); scene.add(s); }

// stage (outline inferred from Fig. 4; height unknown)
const pickables = [];
const objects = new Map();
for (const f of M.features) {
  const shape = new THREE.Shape(f.outline_m.map(([x, z]) => new THREE.Vector2(x, -z)));
  const col = STATE_HEX[f.state];
  const fill = new THREE.Mesh(new THREE.ShapeGeometry(shape), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.16 }));
  fill.rotation.x = -Math.PI / 2; fill.position.y = 0.012;
  fill.userData.id = f.id;
  scene.add(fill); pickables.push(fill);
  const outline = line(f.outline_m.map(([x, z]) => [x, 0.015, z]), col);
  scene.add(outline);
  const h = f.height.si.value;
  const top = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.ExtrudeGeometry(shape, { depth: h, bevelEnabled: false })),
    new THREE.LineDashedMaterial({ color: STATE_HEX.unknown, dashSize: 0.25, gapSize: 0.18 }));
  top.rotation.x = -Math.PI / 2; top.computeLineDistances();
  scene.add(top); layers.volumes.push(top);
  const s = textSprite('STAGE', { size: 0.6, weight: 400, color: '#bdbdbd' });
  s.position.set(0, 0.1, (f.outline_m[0][1] + f.outline_m[5][1]) / 2);
  scene.add(s); layers.labels.push(s);
  objects.set(f.id, { feature: f, mats: [fill.material], base: [0.16] });
}

// equipment instances
for (const inst of M.instances) {
  const eq = eqById[inst.equipment];
  const g = new THREE.Group();
  g.position.set(...inst.position);
  g.rotation.y = -THREE.MathUtils.degToRad(inst.rot_deg || 0);
  scene.add(g);
  const posCol = STATE_HEX[inst.states.position];
  const mats = [];
  const [w, h, d] = inst.size;
  const unidentified = eq.role === 'unknown';

  if (inst.equipment === 'tweeter-array') {
    // four tweeters on a plate at 90 degrees (Fig. 2); hung from the ceiling
    const mat = new THREE.MeshBasicMaterial({ color: posCol, transparent: true, opacity: 0.95 });
    for (let k = 0; k < 4; k++) {
      const cone = new THREE.Mesh(new THREE.ConeGeometry(w * 0.16, w * 0.42, 20, 1, true), mat);
      cone.rotation.z = Math.PI / 2;
      const arm = new THREE.Group();
      arm.rotation.y = k * Math.PI / 2;
      cone.position.x = w * 0.28;
      arm.add(cone);
      g.add(arm);
      cone.userData.id = inst.id; pickables.push(cone);
    }
    const hang = line([[0, 0, 0], [0, H - inst.position[1], 0]], 0x8a8a8a, 0.7);
    g.add(hang);
    const drop = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, -inst.position[1], 0)]),
      new THREE.LineDashedMaterial({ color: posCol, dashSize: 0.15, gapSize: 0.15, transparent: true, opacity: 0.6 }));
    drop.computeLineDistances(); g.add(drop);
    const dot = new THREE.Mesh(new THREE.CircleGeometry(0.22, 24), new THREE.MeshBasicMaterial({ color: posCol, transparent: true, opacity: 0.85 }));
    dot.rotation.x = -Math.PI / 2; dot.position.y = -inst.position[1] + 0.02;
    dot.userData.id = inst.id; pickables.push(dot); g.add(dot);
    mats.push(mat, dot.material);
  } else {
    const fill = new THREE.Mesh(new THREE.PlaneGeometry(w, d),
      new THREE.MeshBasicMaterial({ color: posCol, transparent: true, opacity: unidentified ? 0.35 : 0.85 }));
    fill.rotation.x = -Math.PI / 2; fill.position.y = 0.02;
    fill.userData.id = inst.id; pickables.push(fill); g.add(fill);
    mats.push(fill.material);
    const box = new THREE.BoxGeometry(w, h, d);
    if (inst.states.height === 'unknown') {
      const dashed = new THREE.LineSegments(new THREE.EdgesGeometry(box),
        new THREE.LineDashedMaterial({ color: STATE_HEX.unknown, dashSize: 0.18, gapSize: 0.12 }));
      dashed.position.y = h / 2; dashed.computeLineDistances();
      const ghost = new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.035, depthWrite: false }));
      ghost.position.y = h / 2; ghost.userData.id = inst.id; pickables.push(ghost);
      g.add(dashed, ghost);
      layers.volumes.push(dashed, ghost);
      if (unidentified) layers.unidentified.push(dashed, ghost);
    } else {
      const solid = new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: STATE_HEX[inst.states.height] }));
      solid.position.y = h / 2; solid.userData.id = inst.id; pickables.push(solid); g.add(solid);
    }
    if (unidentified) layers.unidentified.push(fill);
  }
  const lab = textSprite(eq.glyph, { size: 0.7 });
  lab.position.set(0, inst.equipment === 'tweeter-array' ? 0.6 : h + 0.45, 0);
  g.add(lab); layers.labels.push(lab);
  if (unidentified) layers.unidentified.push(lab);
  objects.set(inst.id, { inst, group: g, mats, base: mats.map(m => m.opacity) });
}

// ---------- view + layers ----------
function fitOrtho() {
  const { clientWidth: cw, clientHeight: ch } = stageEl;
  const aspect = cw / ch;
  const needW = W + 9, needH = L + 7;
  let hh = needH / 2;
  if (hh * aspect < needW / 2) hh = needW / 2 / aspect;
  Object.assign(ortho, { left: -hh * aspect, right: hh * aspect, top: hh, bottom: -hh });
  ortho.updateProjectionMatrix();
}
function resize() {
  const { clientWidth: cw, clientHeight: ch } = stageEl;
  renderer.setSize(cw, ch, false);
  persp.aspect = cw / ch; persp.updateProjectionMatrix();
  walkCam.aspect = cw / ch; walkCam.updateProjectionMatrix();
  night?.resize(cw, ch);
  fitOrtho();
  drawPhoto();
}
new ResizeObserver(resize).observe(stageEl);

const pressed = (btn, on) => btn.setAttribute('aria-pressed', String(on));
let view = 'perspective';
const hud = document.getElementById('hud');
const photoEl = document.getElementById('photo');
function setView(name) {
  if (view === 'night') night.exit();
  view = name;
  camera = { plan: ortho, walk: walkCam }[name] || persp;
  orbit.enabled = name === 'perspective';
  pan.enabled = name === 'plan';
  hud.hidden = name !== 'walk';
  photoEl.hidden = name !== 'photo';
  canvas.hidden = name === 'photo';
  document.getElementById('legend').hidden = name === 'night' || name === 'photo';
  if (name === 'plan') { ortho.zoom = 1; pan.target.set(0, 0, 0); ortho.position.set(0, 60, 0); ortho.updateProjectionMatrix(); }
  if (name === 'night') night.enter();
  if (name === 'photo') drawPhoto();
  if (name === 'walk') canvas.focus();
  document.querySelectorAll('[data-view]').forEach(x => pressed(x, x.dataset.view === name));
}
document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => setView(b.dataset.view)));

// walk: arrows/WASD to move, drag to look
canvas.tabIndex = 0;
addEventListener('keydown', e => { if (view === 'walk' && /^(Arrow|Key[WASDQE])/.test(e.code)) { walk.keys.add(e.code); e.preventDefault(); } });
addEventListener('keyup', e => walk.keys.delete(e.code));
let look = null;
canvas.addEventListener('pointerdown', e => { if (view === 'walk') look = [e.clientX, e.clientY, walk.yaw, walk.pitch]; });
addEventListener('pointerup', () => { look = null; });
canvas.addEventListener('pointermove', e => {
  if (!look) return;
  walk.yaw = look[2] - (e.clientX - look[0]) * 0.004;
  walk.pitch = Math.max(-1.2, Math.min(1.2, look[3] - (e.clientY - look[1]) * 0.004));
});
function stepWalk(dt) {
  const k = walk.keys, sp = (k.has('ShiftLeft') ? 6 : 2.5) * dt;
  const f = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0);
  const r = (k.has('KeyD') ? 1 : 0) - (k.has('KeyA') ? 1 : 0);
  walk.yaw += ((k.has('ArrowLeft') ? 1 : 0) - (k.has('ArrowRight') ? 1 : 0)) * 1.6 * dt;
  const p = walkCam.position;
  p.x += (-Math.sin(walk.yaw) * f + Math.cos(walk.yaw) * r) * sp;
  p.z += (-Math.cos(walk.yaw) * f - Math.sin(walk.yaw) * r) * sp;
  p.x = Math.max(-W / 2 + 0.3, Math.min(W / 2 - 0.3, p.x));
  p.z = Math.max(-L / 2 + 0.3, Math.min(L / 2 - 0.3, p.z));
  walkCam.rotation.set(walk.pitch, walk.yaw, 0, 'YXZ');
  const g = SF.grid;
  const c = Math.max(0, Math.min(g.nx - 1, Math.round((p.x - g.x0) / g.step_m)));
  const rr = Math.max(0, Math.min(g.nz - 1, Math.round((p.z - g.z0) / g.step_m)));
  const db = SF.maps_half_db[heatState.reversed][heatState.fi][rr * g.nx + c] / 2;
  hud.innerHTML = `x <span class="num">${p.x.toFixed(1)}</span> m · z <span class="num">${p.z.toFixed(1)}</span> m · ${SF.freqs_hz[heatState.fi]} Hz <span class="num">${db > 0 ? '+' : ''}${db.toFixed(1)} dB</span>${heatState.reversed !== 'all' ? ' · ' + heatState.reversed + ' reversed' : ''}`;
}

// photo match: flat drawing over Fig. 3, built from the data
const pm = M.photo_matches[0];
const photoImg = document.getElementById('photoImg');
const photoCanvas = document.getElementById('photoLines');
const photoMix = document.getElementById('photoMix');
photoImg.addEventListener('error', () => { photoImg.classList.add('missing'); photoMix.value = 100; drawPhoto(); });
photoImg.src = pm.file;
document.getElementById('photoNote').innerHTML = `${badge(pm.method.state)}${esc(pm.method.value)} ${esc(pm.check.value)} ${refs(pm.refs)}`;
photoMix.addEventListener('input', drawPhoto);
let photoR = null;
function drawPhoto() {
  if (photoEl.hidden) return;
  const r = photoCanvas.getBoundingClientRect();
  if (!r.width) return;
  photoR ??= new THREE.WebGLRenderer({ canvas: photoCanvas, antialias: true, alpha: true });
  photoR.setPixelRatio(Math.min(devicePixelRatio, 2));
  photoR.setSize(r.width, r.height, false);
  const { w, h } = pm.crop_px, mp = pm.mouth_px;
  const lev = eqById.levan.params, ult = eqById.ultima.params;
  const mw = lev.mouth_width.si.value, mh = lev.mouth_height.si.value;
  const s = (mp.right - mp.left) / mw; // px per metre
  const cam = new THREE.OrthographicCamera(-mp.left / s, (w - mp.left) / s, mp.bottom / s, (mp.bottom - h) / s, -10, 10);
  const sc = new THREE.Scene();
  const rect = (x0, y0, x1, y1, col, a, dashed) => {
    const g = new THREE.BufferGeometry().setFromPoints([[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]].map(([x, y]) => new THREE.Vector3(x, y, 0)));
    const m = dashed ? new THREE.LineDashedMaterial({ color: col, dashSize: 0.05, gapSize: 0.04, transparent: true, opacity: a })
      : new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: a });
    const l = new THREE.Line(g, m); if (dashed) l.computeLineDistances(); sc.add(l);
  };
  const a = photoMix.value / 100;
  rect(0, 0, mw, mh, STATE_HEX.documented, a);
  const cx = mw / 2, uw = ult.width.si.value, uh = ult.height.si.value;
  rect(cx - uw / 2, mh, cx + uw / 2, mh + uh, STATE_HEX.inferred, a);
  const hi = ult.width.range, hh = ult.height.range;
  rect(cx - hi.hi * 0.0254 / 2, mh, cx + hi.hi * 0.0254 / 2, mh + hh.hi * 0.0254, STATE_HEX.inferred, a * 0.5, true);
  photoR.render(sc, cam);
}

let night = null;
const layerOn = { volumes: true, labels: true, unidentified: true, field: false };
layers.field = [heat];
function applyLayers() {
  for (const [k, list] of Object.entries(layers)) for (const o of list) o.visible = true;
  for (const [k, on] of Object.entries(layerOn)) if (!on) for (const o of layers[k]) o.visible = false;
  floor.visible = !layerOn.field;
  if (!selected) render();
}
document.querySelectorAll('[data-layer]').forEach(b => b.addEventListener('click', () => {
  layerOn[b.dataset.layer] = !layerOn[b.dataset.layer];
  pressed(b, layerOn[b.dataset.layer]);
  applyLayers();
}));

document.getElementById('legend').innerHTML =
  ['documented', 'corroborated', 'inferred', 'unknown'].map(s =>
    `<li><span class="sw" style="background:var(--${s})"></span>${s}</li>`).join('') +
  `<li><span class="sw dash"></span>placeholder size</li>`;

// ---------- picking ----------
const ray = new THREE.Raycaster();
let down = null, selected = null;
canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  const hit = ray.intersectObjects(pickables.filter(o => o.visible && (o.parent?.visible ?? true)), false)[0];
  select(hit ? hit.object.userData.id : null);
});

function select(id) {
  selected = id;
  for (const [oid, o] of objects) o.mats.forEach((m, i) => { m.opacity = !id || oid === id ? o.base[i] : o.base[i] * 0.3; });
  render();
}

// ---------- signal chains ----------
const S = M.signal;
const nodeById = Object.fromEntries(S.nodes.map(n => [n.id, n]));
const adj = {};
for (const [a, b] of S.edges) (adj[a] ||= []).push(b);
function pathTo(target) {
  const prev = { tt1: null }, q = ['tt1'];
  while (q.length) {
    const n = q.shift();
    if (n === target) break;
    for (const m of adj[n] || []) if (!(m in prev)) { prev[m] = n; q.push(m); }
  }
  if (!(target in prev)) return null;
  const p = []; for (let n = target; n; n = prev[n]) p.unshift(n);
  return p;
}
function chainHtml(eqId) {
  const groups = S.nodes.filter(n => n.equipment === eqId);
  if (!groups.length) return '<p>Not in the block diagram.</p>';
  return groups.map(gn => {
    const p = pathTo(gn.id);
    const segs = [];
    p.forEach((n, i) => {
      const band = i > 0 && S.edge_bands[`${p[i - 1]}>${n}`];
      if (band) segs.push(`<span class="band">${band} ${S.crossover.bands_hz[band].join('–')} Hz</span>`);
      segs.push(`<b>${esc(nodeById[n].label)}</b>`);
    });
    return `<p class="chain">${segs.join(' → ')}${gn.note ? `<span class="note">${esc(gn.note)}</span>` : ''}</p>`;
  }).join('');
}

// ---------- inspector ----------
const aside = document.getElementById('inspector');
const snap = M.snapshot;
document.getElementById('subtitle').textContent = `${snap.address} · dance floor · AES paper, October 1980`;

function overview() {
  const r = M.room;
  const a = M.acoustics.t60_measured;
  const reviewed = s => s.reviewed ? `read ${s.reviewed}` : 'not yet read';
  return `
  <h2>Dance floor, 1977–1980</h2>
  <p class="lede">${esc(snap.configuration)}.</p>
  <p>${esc(snap.date_range.note)}</p>
  <p>${refs(snap.refs)}</p>
  <h3>History</h3>
  <table>${['construction_parties', 'opened', 'long_died', 'closed', 'system_fate', 'demolished'].filter(k => k in M.history).map(k => paramRow(k, M.history[k])).join('')}</table>
  <h3>Room</h3>
  <table>${['length', 'width', 'height', 'volume', 'surface_area', 'orientation', 'shape'].map(k => paramRow(k, r[k])).join('')}</table>
  <h3>Reverberation, ${esc(a.date)}</h3>
  <table><tr><th>Band</th><td class="num">${a.bands_hz.map(b => b >= 1000 ? b / 1000 + 'k' : b).join(' · ')} Hz</td></tr>
  <tr><th>T60, empty</th><td>${badge(a.state)}<span class="num">${a.t60_s.join(' · ')} s</span><span class="note">${refs(a.refs)}</span></td></tr>
  ${paramRow('target', M.acoustics.t60_target)}${paramRow('achieved', M.acoustics.t60_achieved)}${paramRow('treatment', M.acoustics.treatment)}</table>
  ${acousticsHtml()}
  <h3>Open questions</h3>
  <ul class="plain">${M.questions.map(q => `<li>${esc(q.text)}<span class="note">${refs(q.refs)}</span></li>`).join('')}</ul>
  <h3>Not modelled</h3>
  <ul class="plain">${M.not_modelled.map(n => `<li>${esc(n.item)}<span class="note">${esc(n.reason)}</span></li>`).join('')}</ul>
  <h3>Sources</h3>
  ${sourcesHtml()}`;
}

const KIND_ORDER = ['primary', 'first-person', 'archive', 'catalogue', 'secondary', 'tertiary'];
const KIND_LABEL = { primary: 'Primary', 'first-person': 'First-person', archive: 'Archives and photographs', catalogue: 'Catalogue', secondary: 'Secondary', tertiary: 'Tertiary' };
function sourcesHtml() {
  return KIND_ORDER.map(k => {
    const list = M.sources.filter(s => s.kind === k);
    if (!list.length) return '';
    return `<p class="ref" style="margin-block:14px 2px;text-transform:uppercase;letter-spacing:.06em">${KIND_LABEL[k]}</p>
    <ul class="plain">${list.map(s => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>
      <span class="note">${esc((s.authors || []).join(', '))}${s.date ? ' · ' + esc(s.date) : ''} · ${s.reviewed ? 'read' : 'search result only'}</span>
      <span class="note">${esc(s.review_note || '')}</span><span class="note">${esc(s.rights)}</span></li>`).join('')}</ul>`;
  }).join('');
}

function acousticsHtml() {
  const t = AC.t60_prediction, lt = AC.layout_test, f = SF.freqs_hz[heatState.fi];
  const row = (lab, arr) => `<tr><th>${lab}</th>${arr.map(v => `<td class="num">${v == null ? '—' : v}</td>`).join('')}</tr>`;
  const fieldCtl = layerOn.field ? `
    <p><label>Frequency <span class="num" id="fval">${f} Hz</span><br>
    <input id="freq" type="range" min="0" max="${SF.freqs_hz.length - 1}" value="${heatState.fi}" style="inline-size:100%"></label></p>
    <p><label>Reversed horn <select id="rev">${['all', ...SF.sources].map(k =>
      `<option value="${k}"${k === heatState.reversed ? ' selected' : ''}>${k === 'all' ? 'None' : k}</option>`).join('')}</select></label></p>
    <p class="ref"><span class="num">${HEAT_LO} dB</span> <span class="sw" style="inline-size:120px;block-size:8px;vertical-align:middle;background:linear-gradient(90deg,${RAMP.map(c => `rgb(${c})`).join(',')})"></span> <span class="num">+${HEAT_HI} dB</span></p>` : '';
  return `
  <h3>Reverb after treatment, predicted</h3>
  <table><tr><th>Hz</th>${t.bands_hz.map(b => `<td class="num">${b >= 1000 ? b / 1000 + 'k' : b}</td>`).join('')}</tr>
  ${row('Empty, measured', t.measured_empty_s)}${row('Treated, on wall', t.mountings.A.t60_s)}${row('Treated, hung', t.mountings.E405.t60_s)}</table>
  <p>${badge('inferred')}1 in fibreglass sized to bring 1 kHz to the 1 s target leaves 125 Hz at 1.7–2.5 s. The paper found T60 still too high at 63 and 125 Hz after the first installation. <a class="ref" href="${esc(AC.absorber_source.url)}" target="_blank" rel="noopener">Owens Corning 703 data</a></p>
  <h3>Sub-bass field</h3>
  <p>${badge('inferred')}${esc(SF.condition)} ${esc(SF.method)}</p>
  <div class="seg" style="inline-size:max-content"><button id="fieldBtn" aria-pressed="${layerOn.field}">Show on floor</button></div>
  ${fieldCtl}
  <h3>Polarity test, ${lt.band_hz[0]}–${lt.band_hz[1]} Hz</h3>
  <table><tr><th>Levan layout</th><td>Empty</td><td>Treated</td></tr>
  ${lt.layouts.map(r => `<tr><th>${esc(r.label)}</th><td class="num">${r['empty_2.5s'] > 0 ? '+' : ''}${r['empty_2.5s']} dB</td><td class="num">${r.treated_1s > 0 ? '+' : ''}${r.treated_1s} dB</td></tr>`).join('')}</table>
  <p>${esc(lt.finding)}</p>`;
}

function instancePanel(id) {
  const o = objects.get(id);
  if (o.feature) {
    const f = o.feature;
    return `<button class="back">← Overview</button><h2>${esc(f.name)}</h2>
      <table>${paramRow('outline', { value: 'Digitised from Fig. 4', state: f.state, refs: f.refs, note: f.note })}${paramRow('height', f.height)}</table>`;
  }
  const i = o.inst, e = eqById[i.equipment];
  const [x, y, z] = i.position, [w, h, d] = i.size;
  const fig4 = [{ source: 'aes1980', loc: 'fig4' }];
  const rows = [
    paramRow('plan_position', { value: `x ${fmt(x)} m, z ${fmt(z)} m`, state: i.states.position, refs: fig4, note: 'Fig. 4 mark scaled to the Fig. 7 room. The sketch is not to scale.' }),
    paramRow('footprint', { value: `${fmt(w)} × ${fmt(d)} m`, state: i.states.footprint, refs: fig4, note: i.equipment === 'tweeter-array' ? 'Plate size not given.' : 'Size of the glyph on the sketch.' }),
    i.states.elevation ? paramRow('hang_height', { value: `${fmt(y)} m (9 ft)`, state: i.states.elevation, refs: [{ source: 'aes1980', loc: 'p2' }] }) : '',
    i.equipment !== 'tweeter-array' ? paramRow('height', { value: i.states.height === 'unknown' ? null : `${fmt(h)} m`, state: i.states.height, si: i.states.height === 'unknown' ? { value: h, unit: 'm' } : undefined }) : '',
  ].join('');
  const qs = M.questions.filter(q => (q.about || []).includes(i.equipment));
  return `<button class="back">← Overview</button>
  <h2>${esc(e.name)} <span class="ref">${esc(e.glyph)} · ${esc(i.id)}</span></h2>
  <p class="lede">${esc(e.description)}</p>
  ${i.note ? `<p>${esc(i.note)}</p>` : ''}
  <h3>Placement</h3><table>${rows}</table>
  <h3>Specification</h3><table>${Object.entries(e.params).map(([k, p]) => paramRow(k, p)).join('')}</table>
  <h3>Signal path</h3>${chainHtml(i.equipment)}
  ${qs.length ? `<h3>Open questions</h3><ul class="plain">${qs.map(q => `<li>${esc(q.text)}</li>`).join('')}</ul>` : ''}
  <h3>Sources</h3><p>${refs(e.refs)}</p>`;
}

function render() {
  aside.innerHTML = selected ? instancePanel(selected) : overview();
  aside.scrollTop = 0;
  aside.querySelector('.back')?.addEventListener('click', () => select(null));
  aside.querySelector('#fieldBtn')?.addEventListener('click', () => { const y = aside.scrollTop; layerOn.field = !layerOn.field; applyLayers(); aside.scrollTop = y; });
  aside.querySelector('#freq')?.addEventListener('input', e => {
    heatState.fi = +e.target.value; paintHeat();
    aside.querySelector('#fval').textContent = SF.freqs_hz[heatState.fi] + ' Hz';
  });
  aside.querySelector('#rev')?.addEventListener('change', e => { heatState.reversed = e.target.value; paintHeat(); });
}
render();

night = makeNight(renderer, canvas, M);
setView("plan");
resize();
let last = performance.now();
renderer.setAnimationLoop(now => {
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (view === 'photo') return;
  if (view === 'night') { night.render(now); return; }
  if (view === 'walk') stepWalk(dt);
  else (camera === persp ? orbit : pan).update();
  renderer.render(scene, camera);
});
window.__model = M; // for checks
