// Night: the room as a line drawing in the cathedral style (after voicer's
// minster/lineart.js): black, fog, edges only, bloom, drawn in from the stage.
// The pulse is a picture, not a sound claim: Levans breathe at 120 BPM,
// tweeter arrays flash on the off-beat.
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const STONE = new THREE.Color(0xe9e7e1);
const GLASS = new THREE.Color(0xff3d6e);
const ALPHA = { documented: 1, corroborated: 0.85, inferred: 0.75, unknown: 0.35 };

function lines(pos, col, alpha) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  const m = new THREE.LineBasicMaterial({ color: col.clone().multiplyScalar(alpha), transparent: true, opacity: 0, fog: true });
  const L = new THREE.LineSegments(g, m);
  L.userData.alpha = 1;
  return L;
}

export function makeNight(renderer, canvas, M) {
  const [W, H, L] = M.room.box_m;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  scene.fog = new THREE.FogExp2(0x000000, 0.018);
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 400);
  camera.position.set(W * 1.35, 11, L * 1.15);
  const controls = new OrbitControls(camera, canvas);
  controls.target.set(0, 1.5, 0);
  controls.autoRotate = true; controls.autoRotateSpeed = 0.35;
  controls.enableDamping = true; controls.maxPolarAngle = Math.PI * 0.49;
  controls.enabled = false;

  const all = [], levans = [], tweeters = [];
  const add = (Lns, order) => { Lns.userData.order = order; scene.add(Lns); all.push(Lns); return Lns; };

  // room and floor
  const box = new THREE.EdgesGeometry(new THREE.BoxGeometry(W, H, L));
  box.translate(0, H / 2, 0);
  add(lines(Array.from(box.attributes.position.array), STONE, 0.45), 0);
  const grid = [];
  for (let x = Math.ceil(-W / 2); x <= W / 2; x++) grid.push(x, 0.01, -L / 2, x, 0.01, L / 2);
  for (let z = Math.ceil(-L / 2); z <= L / 2; z++) grid.push(-W / 2, 0.01, z, W / 2, 0.01, z);
  add(lines(grid, STONE, 0.07), 0);

  // stage outline (from the stage end, first)
  for (const f of M.features) {
    const p = [];
    for (let i = 0; i < f.outline_m.length - 1; i++) {
      const [a, b] = [f.outline_m[i], f.outline_m[i + 1]];
      p.push(a[0], 0.02, a[1], b[0], 0.02, b[1]);
      p.push(a[0], f.height.si.value, a[1], b[0], f.height.si.value, b[1]);
    }
    add(lines(p, STONE, ALPHA[f.state]), 1);
  }

  // cabinets and arrays
  const v = new THREE.Vector3();
  for (const i of M.instances) {
    const [w, h, d] = i.size;
    const g = new THREE.Group();
    g.position.set(...i.position);
    g.rotation.y = -THREE.MathUtils.degToRad(i.rot_deg || 0);
    g.updateMatrixWorld(true);
    let seg;
    if (i.equipment === 'tweeter-array') {
      seg = [];
      for (let k = 0; k < 4; k++) {
        const a0 = (k * Math.PI) / 2;
        for (let s = 0; s < 16; s++) {
          const a = (s / 16) * Math.PI * 2, b = ((s + 1) / 16) * Math.PI * 2, r = w * 0.16, c = w * 0.38;
          // ring facing outward along (cos a0, 0, -sin a0), in the plane of (sin a0, 0, cos a0) and up
          const P = (t) => [Math.cos(a0) * c + Math.sin(a0) * Math.cos(t) * r, Math.sin(t) * r, -Math.sin(a0) * c + Math.cos(a0) * Math.cos(t) * r];
          seg.push(...P(a), ...P(b));
        }
      }
      seg.push(0, 0, 0, 0, H - i.position[1], 0);
    } else {
      const e = new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d));
      e.translate(0, h / 2, 0);
      seg = Array.from(e.attributes.position.array);
    }
    for (let k = 0; k < seg.length; k += 3) {
      v.set(seg[k], seg[k + 1], seg[k + 2]).applyMatrix4(g.matrixWorld);
      seg[k] = v.x; seg[k + 1] = v.y; seg[k + 2] = v.z;
    }
    const isLevan = i.equipment === 'levan';
    const Lns = add(lines(seg, isLevan ? GLASS : STONE, ALPHA[i.state === 'unknown' && i.states.position ? i.states.position : i.state]), 2);
    Lns.userData.base = Lns.material.color.clone();
    if (isLevan) levans.push(Lns);
    if (i.equipment === 'tweeter-array') tweeters.push(Lns);
  }

  // draw-in order: from the stage end towards the far wall
  for (const Lns of all) {
    Lns.geometry.computeBoundingSphere();
    const z = Lns.geometry.boundingSphere.center.z;
    Lns.userData.rank = Lns.userData.order === 0 ? 0 : Math.min(0.95, Math.max(0.05, (L / 2 - z) / L));
  }

  let composer = null, size = [1, 1];
  function ensureComposer() {
    if (composer) return;
    composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(...size), 1.15, 0.55, 0.35));
    composer.addPass(new OutputPass());
    composer.setSize(...size);
  }
  let t0 = 0;
  const BPM = 120;
  return {
    camera, controls,
    resize(w, h) { size = [w, h]; camera.aspect = w / h; camera.zoom = Math.min(1, .87 * camera.aspect); camera.updateProjectionMatrix(); composer?.setSize(w, h); },
    enter() {
      ensureComposer();
      renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
      controls.enabled = true; t0 = performance.now();
    },
    exit() { renderer.toneMapping = THREE.NoToneMapping; renderer.toneMappingExposure = 1; controls.enabled = false; },
    render(now, energy) {
      const t = (now - t0) / 1000;
      const u = Math.min(1, .25 + t / 1.5);
      for (const Lns of all) Lns.material.opacity = Math.min(1, Math.max(0, (u - Lns.userData.rank * 0.85) / 0.15));
      const beat = ((t * BPM) / 60) % 1;
      const kick = energy ? energy[0] ** 3 : Math.exp(-beat * 7);
      const hat = energy ? energy[1] ** 2 : Math.exp(-((beat + 0.5) % 1) * 12);
      for (const Lns of levans) Lns.material.color.copy(Lns.userData.base).multiplyScalar(1 + 2.2 * kick * u);
      for (const Lns of tweeters) Lns.material.color.copy(Lns.userData.base).multiplyScalar(1 + 1.8 * hat * u);
      controls.update();
      composer.render();
    },
  };
}
