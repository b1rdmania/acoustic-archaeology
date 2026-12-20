import {makeNight} from './night.js?v=6';
import * as loop from './loop.js';
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
const M = await (await fetch('model.json', { cache: 'no-cache' })).json();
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
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x0f0f0f);
const scene = new THREE.Scene();

const persp = new THREE.PerspectiveCamera(40, 1, 0.1, 500);
persp.position.set(W * 2.2, 27, L * 0.22);
const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
ortho.position.set(0, 60, 0);
ortho.up.set(0, 0, -1);
ortho.lookAt(0, 0, 0);

// Leave ordinary wheel scrolling to the document.
canvas.addEventListener('wheel', event => {
  if (!event.ctrlKey && !event.metaKey) event.stopImmediatePropagation();
}, {capture: true});
const orbit = new OrbitControls(persp, canvas);
orbit.target.set(0, 1, 0);
orbit.maxPolarAngle = Math.PI * 0.495;
orbit.enableDamping = true;
const pan = new OrbitControls(ortho, canvas);
pan.enableRotate = false;
pan.screenSpacePanning = true;
pan.enabled = false;
let camera = persp;
let mode = 'perspective';
let night;
orbit.saveState();
pan.saveState();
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

const dimLabel = (t, pos) => { const s = textSprite(t, { size: 0.64, color: '#9a9a9a', weight: 400 }); s.position.set(...pos); scene.add(s); layers.labels.push(s); };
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
  const { clientWidth: cw, clientHeight: ch } = canvas;
  const aspect = cw / ch;
  const needW = W + 9, needH = L + 10;
  let hh = needH / 2;
  if (hh * aspect < needW / 2) hh = needW / 2 / aspect;
  Object.assign(ortho, { left: -hh * aspect, right: hh * aspect, top: hh, bottom: -hh });
  ortho.updateProjectionMatrix();
}
function resize() {
  const { clientWidth: cw, clientHeight: ch } = canvas;
  if (!cw || !ch) return;
  renderer.setSize(cw, ch, false);
  persp.aspect = cw / ch;
  persp.zoom = Math.min(1.06, persp.aspect * 0.92); persp.updateProjectionMatrix();
  fitOrtho();
  night?.resize(cw,ch);
}
new ResizeObserver(resize).observe(canvas);

const layerOn = { volumes: true, labels: true, unidentified: true };

function applyLayers() {
  for (const [k, list] of Object.entries(layers)) for (const o of list) o.visible = true;
  for (const [k, on] of Object.entries(layerOn)) if (!on) for (const o of layers[k]) o.visible = false;

  if (!selected) render();
}
document.getElementById('legend').innerHTML =
  ['documented', 'corroborated', 'inferred', 'unknown'].map(s =>
    `<li><span class="sw" style="background:var(--${s})"></span>${s}</li>`).join('') +
  `<li><span class="sw dash"></span>placeholder size</li>`;

// ---------- picking ----------
const ray = new THREE.Raycaster();
let down = null, selected = null;
canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (mode === 'night' || !down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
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
  const routes = groups.map(gn => {
    const p = pathTo(gn.id);
    const segs = [];
    p.forEach((n, i) => {
      const band = i > 0 && S.edge_bands[`${p[i - 1]}>${n}`];
      if (band) segs.push(`<span class="band">${band} ${S.crossover.bands_hz[band].join('–')} Hz</span>`);
      segs.push(`<b>${esc(nodeById[n].label)}</b>`);
    });
    return `<p class="chain">${segs.join(' → ')}</p>`;
  });
  return [...new Set(routes)].join('');
}

// ---------- inspector ----------
const aside = document.getElementById('inspector');
function overview() {
  const speakers = ['levan','ultima','waldorf','klipsch','small-sub','tweeter-array'];
  return `
  <h2>Speaker key</h2>
  <p>Select a speaker on the plan or in the list.</p>
  ${speakers.map(type => {
    const e = eqById[type], i = M.instances.find(i => i.equipment === type);
    return `<button class="speaker" data-id="${i.id}"><b>${esc(e.glyph)}</b>${esc(e.name)}</button>`;
  }).join('')}
  <h3>Reading the model</h3>
  <p>Orange marks show estimates. A dashed outline shows an unknown cabinet size.</p>
  <p>${refs([{source:'aes1980',loc:'fig4'},{source:'aes1980',loc:'fig7'}])}</p>
  <p><a href="#feeds">Approximate signal paths ↑</a></p>

  <h3>Drawing layers</h3>
  <div class="seg">${[['volumes','Volumes'],['labels','Labels'],['unidentified','Unknowns']].map(([key,name]) =>
    `<button data-layer="${key}" aria-pressed="${layerOn[key]}">${name}</button>`).join('')}</div>`;
}

function instancePanel(id) {
  const o = objects.get(id);
  if (o.feature) {
    const f = o.feature;
    return `<button class="back">← Speaker key</button><h2>${esc(f.name)}</h2>
      <table>${paramRow('outline', { value: 'Digitised from Fig. 4', state: f.state, refs: f.refs, note: f.note })}${paramRow('height', f.height)}</table>`;
  }
  const i = o.inst, e = eqById[i.equipment];
  const [x, y, z] = i.position, [w, h, d] = i.size;
  const fig4 = [{ source: 'aes1980', loc: 'fig4' }];
  const rows = [
    paramRow('plan_position', { value: `x ${fmt(x)} m, z ${fmt(z)} m`, state: i.states.position, refs: fig4, note: 'We used the mark in Figure 4 and the room dimensions in Figure 7.' }),
    paramRow('footprint', { value: `${fmt(w)} × ${fmt(d)} m`, state: i.states.footprint, refs: fig4, note: i.equipment === 'tweeter-array' ? 'The paper gives no plate size.' : 'Size of the mark on the plan.' }),
    i.states.elevation ? paramRow('hang_height', { value: `${fmt(y)} m (9 ft)`, state: i.states.elevation, refs: [{ source: 'aes1980', loc: 'p2' }] }) : '',
    i.equipment !== 'tweeter-array' ? paramRow('height', { value: i.states.height === 'unknown' ? null : `${fmt(h)} m`, state: i.states.height, si: i.states.height === 'unknown' ? { value: h, unit: 'm' } : undefined }) : '',
  ].join('');
  const details = Object.entries(e.params)
    .filter(([key, param]) => param.state !== 'unknown' &&
      ['drivers','driver','tweeters','sections','mouth_width','mouth_height','width','depth'].includes(key))
    .map(([key, param]) => paramRow(key, {...param, note: null})).join('');
  return `<button class="back">← Speaker key</button>
  <h2>${esc(e.name)} <span class="ref">${esc(e.glyph)} · ${esc(i.id)}</span></h2>
  <h3>Position on the plan</h3><table>${rows}</table>
  ${details ? `<h3>Cabinet data</h3><table>${details}</table>` : ''}
  <h3>Approximate signal path</h3>${chainHtml(i.equipment)}
  <h3>Sources</h3><p>${refs(e.refs)}</p>`;
}

function render() {
  if (mode === 'night') {
    aside.innerHTML = `<h2>Night · Test loop</h2>
      <p>King Street · 120 BPM · 16 s loop</p>
      <div class="seg"><button id="play" aria-pressed="false">Play loop</button></div>
      <p>The red lines show the Levan horns. The lights change with the test loop.</p>
      <p class="ref">The test loop has no room effects.</p>`;
    const button = aside.querySelector('#play');
    button.onclick = async () => {
      const playing = button.getAttribute('aria-pressed') === 'true';
      if (playing) loop.pause();
      else {
        try { await loop.play(); }
        catch { button.textContent = 'Retry playback'; return; }
        if (!button.isConnected || !running) { loop.pause(); return; }
      }
      button.textContent = playing ? 'Play loop' : 'Stop loop';
      button.setAttribute('aria-pressed', String(!playing));
    };
    return;
  }
  aside.innerHTML = selected ? instancePanel(selected) : overview();
  aside.scrollTop = 0;
  aside.querySelectorAll('[data-id]').forEach(b => b.onclick = () => select(b.dataset.id));
  aside.querySelectorAll('[data-layer]').forEach(b => b.onclick = () => {
    const y = aside.scrollTop;
    layerOn[b.dataset.layer] = !layerOn[b.dataset.layer];
    applyLayers();
    aside.scrollTop = y;
  });
  aside.querySelector('.back')?.addEventListener('click', () => select(null));
}
render();

let running = false;
export function show(view) {
  if (running && mode === view) return;
  stop();
  mode = view;
  running = true;
  if (mode === 'night' && !night) {
    night = makeNight(renderer, canvas, M);
    night.controls.saveState();
  }
  camera = mode === 'night' ? night.camera : mode === 'perspective' ? persp : ortho;
  orbit.enabled = camera === persp;
  pan.enabled = camera === ortho;
  document.querySelector('#legend').hidden = mode === 'night';
  if (mode === 'night') select(null);
  applyLayers();
  resize();
  if (mode === 'night') night.enter();
  renderer.setAnimationLoop(now => {
    if (mode === 'night') return night.render(now, loop.energy());
    (orbit.enabled ? orbit : pan).update();
    renderer.render(scene, camera);
  });
}

export function zoom(action) {
  const controls = mode === 'night' ? night.controls : orbit.enabled ? orbit : pan;
  if (action === 'reset') {
    controls.reset();
    resize();
    return;
  }
  const factor = action === 'in' ? 1.25 : .8;
  if (camera === ortho) {
    camera.zoom = THREE.MathUtils.clamp(camera.zoom * factor, .35, 12);
    camera.updateProjectionMatrix();
  } else {
    const offset = camera.position.clone().sub(controls.target);
    offset.setLength(THREE.MathUtils.clamp(offset.length()/factor, 1, 120));
    camera.position.copy(controls.target).add(offset);
  }
  controls.update();
}

export function stop() {
  if (!running) return;
  running = false;
  if (mode === 'night') {
    night.exit();
    loop.pause();
  }
  renderer.setAnimationLoop(null);
}
