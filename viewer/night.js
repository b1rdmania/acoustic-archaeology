import {lightField} from './listening.js';
// Night: the room as a line drawing in the cathedral style (after voicer's
// minster/lineart.js): black, fog, edges only, bloom, drawn in from the stage.
// Cabinet brightness follows playback levels.
import {colours} from './player.js?v=3';
import {cabinetLines} from './cabinets.js';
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

export function makeNight(renderer, canvas, M,booth) {
  const [W, H, L] = M.room.box_m;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  scene.fog = new THREE.FogExp2(0x000000, 0.018);
  const field=lightField(scene,W,L);
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 400);
  camera.position.set(W * 1.35, 11, L * 1.15);
  const controls = new OrbitControls(camera, canvas);
  controls.target.set(0, 1.5, 0);
  controls.autoRotate = true; controls.autoRotateSpeed = 0.35;
  controls.enableDamping = true; controls.maxPolarAngle = Math.PI * 0.49;
  controls.enabled = false;

  const all = [], cabinets = new Map();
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
      seg = [...e.attributes.position.array,...cabinetLines(i)];
    }
    for (let k = 0; k < seg.length; k += 3) {
      v.set(seg[k], seg[k + 1], seg[k + 2]).applyMatrix4(g.matrixWorld);
      seg[k] = v.x; seg[k + 1] = v.y; seg[k + 2] = v.z;
    }
    const isLevan = i.equipment === 'levan';
    const Lns = add(lines(seg, isLevan ? GLASS : STONE, ALPHA[i.state === 'unknown' && i.states.position ? i.states.position : i.state]), 2);
    Lns.userData.base = Lns.material.color.clone();
    cabinets.set(i.id,Lns);
  }

  // Trace the same booth envelope as the inspection view.
  const outline=[];
  booth.updateMatrixWorld();
  booth.traverse(o=>{
    if(!o.geometry || o.geometry.parameters?.width<.35 || o.geometry.parameters?.radiusTop<.1 || o.geometry.type==='RingGeometry')return;
    const e=new THREE.EdgesGeometry(o.geometry,25);
    e.applyMatrix4(o.matrixWorld);
    outline.push(...e.attributes.position.array);
    e.dispose();
  });
  add(lines(outline,new THREE.Color(0x7addd3),.48),1);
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
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(...size), .42, .24, .55));
    composer.addPass(new OutputPass());
    composer.setSize(...size);
  }
  let t0 = 0;

  return {
    camera, controls,
    resize(w, h) { size = [w, h]; camera.aspect = w / h; camera.updateProjectionMatrix(); composer?.setSize(w, h); },
    enter() {
      if(document.body.classList.contains('listening')){
        camera.position.set(20,13,27).multiplyScalar(Math.max(1,.78*innerHeight/innerWidth));
        controls.target.set(0,1.2,0);
      }
      ensureComposer();
      renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
      controls.enabled = true; t0 = performance.now();
    },
    exit() { renderer.toneMapping = THREE.NoToneMapping; renderer.toneMappingExposure = 1; controls.enabled = false; },
    place(i,x,z) {cabinets.get(i.id).position.set(x-i.position[0],0,z-i.position[2]);},
    render(now,player,selected) {
      const t = (now - t0) / 1000;
      const live=document.body.classList.contains('listening');
      field(live,t,player);
      const u = Math.min(1, t / (live?1.5:4));
      for (const Lns of all) Lns.material.opacity = Math.min(1, Math.max(0, (u - Lns.userData.rank * 0.85) / 0.15));
      for(const [id,obj] of cabinets) {
        const energy=player.intensity(id);
        const feed=player.feeds(id)[0];
        obj.material.color.copy(obj.userData.base);
        if(feed) obj.material.color.set(live?(feed.band==="sub"?0xa7ddff:0xfff7eb):colours[feed.band]).multiplyScalar((selected===id?1.3:.36)+energy*(live?4:1.45));
      }
      controls.update();
      composer.render();
    },
  };
}
