// The Saint (1980) inside the Commodore / Fillmore East (1926): the Blender model (tools/saint_blender.py),
// exported by tools/saint_glb.py, shown with orbit controls and the same five views as the renders.
// Objects south of the section plane carry extras.south and hide with "Section cut".
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const FT = 0.3048;
// model frame (Blender, Z up): X east, Y north, Z up. glTF/three: (x, z, -y).
const b2t = (x, y, z) => new THREE.Vector3(x, z, -y);
const DCX = -191.4 * FT, YC = 41.75 * FT, LOUNGE = -3 * FT, DANCE = LOUNGE + 21.3 * FT, R = 38 * FT;

const VIEWS = {
  section: { lens: 17, label: 'Section', pos: [-44, -34, 15], at: [-44, YC + 3, 8.5], cut: true, roof: true,
    h: 'Section through the building',
    p: 'Stage house left, then the 1926 theatre with the dome on its steel table, the lounge underneath, the kept upper balcony, and the lobby and front block on Second Avenue. Theatre shell from the 1925 drawings; Saint levels from the 1981 Industrial Design section.' },
  street: { lens: 22, label: 'Street', pos: [24, -3.5, 1.65], at: [0, 10.5, 8.5], cut: false, roof: true,
    h: 'Second Avenue', p: 'The 1980 front from Terrell\'s elevation. Neighbours, lamps and light are scenery.' },
  dome: { lens: 16, label: 'Dome', pos: [DCX + 6.5, YC + 6.5, DANCE + 1.7], at: [DCX - 1, YC - 1, DANCE + 6.2], cut: false, roof: true,
    h: 'Under the dome', p: '76 ft perforated aluminium dome by Spitz, ribs and hoops (1981 photos), over a black-painted parquet floor. The DJ booth, 20 ft wide and 9 ft high, sits in the riser at the stage end. Sub-bass in the riser, treble speakers on acrylic just inside the skin, long cabinets on the catwalk outside (1981 article). Speaker types and the 16 subs are documented; positions are inferred. Stars are scenery.' },
  lounge: { lens: 15, label: 'Lounge', pos: [DCX + R + 2, YC + 9, LOUNGE + 1.7], at: [DCX - 6, YC - 2, DANCE - 2.5], cut: false, roof: true,
    h: 'The lounge', p: 'Under the dance floor: a dark open floor with a few heavy posts, long steel-grating ramps with ruby neon, stepped carpeted islands and cubes (1981 photos and caption). Ramp routes, column grid and layout are inferred.' },
  aerial: { lens: 30, label: 'Aerial', pos: [30, -55, 70], at: [-44, 16, 4], cut: true, roof: false,
    h: 'The block from above', p: 'Roof off and cut on the centre line. The dome sits about 54 ft in front of the proscenium, its top just under the old ceiling.' },
};

const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0d16);
scene.fog = new THREE.Fog(0x0b0d16, 140, 420);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 2000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0x8899cc, 0x221410, 0.6));
scene.add(new THREE.AmbientLight(0xffffff, 0.15));
const pl = (x, y, z, c, i, d) => { const l = new THREE.PointLight(c, i, d, 1.6); l.position.copy(b2t(x, y, z)); scene.add(l); };
pl(DCX, YC + 2, DANCE + 3, 0xb08cff, 60, 30);          // dome
pl(DCX, YC + 6, LOUNGE + 1.4, 0xff5a40, 40, 25);        // lounge
pl(-75, YC + 4, 0.5, 0xff7a40, 25, 18);                 // bar
pl(-44, YC + 6, 16, 0xffd8a8, 60, 50);                  // house
pl(-20, 12, 4, 0xffc890, 15, 20);                       // lobby
pl(3.2, 12, 5.6, 0xffb870, 12, 15);                     // street lamps
pl(3.2, -2, 5.6, 0xffb870, 12, 15);
const sun = new THREE.DirectionalLight(0x8fa4ff, 0.6); sun.position.set(-60, 80, 40); scene.add(sun);
const ground = new THREE.Mesh(new THREE.PlaneGeometry(800, 800), new THREE.MeshStandardMaterial({ color: 0x0e0e10, roughness: 1 }));
ground.rotation.x = -Math.PI / 2; ground.position.y = -0.31; scene.add(ground);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.55, 0.4, 0.92);
composer.addPass(bloom);
composer.addPass(new OutputPass());

const south = [], roofs = [];
const ROOF = /aud_roof|fly_roof|aud_ceiling|ceiling_dome|truss_|front_roof|lobby_passage_roof/;
const gltf = await new GLTFLoader().loadAsync('saint-model.glb?v=3');
gltf.scene.traverse(o => {
  if (!o.isMesh) return;
  const m = o.material;
  m.side = THREE.DoubleSide;
  if (m.name === 'dome_perforated_aluminium') { m.transparent = true; m.opacity = 0.22; m.depthWrite = false; m.metalness = 0.6; }
  if (m.emissive && m.emissive.getHex()) m.emissiveIntensity = Math.min(m.emissiveIntensity, /star|lamp|red_line/.test(m.name) ? 3 : 1.2);
  let n = o; while (n && !(n.userData && n.userData.south)) n = n.parent;
  if (n) south.push(o);
  let r = o; while (r && !ROOF.test(r.name || '')) r = r.parent;
  if (r) roofs.push(o);
});
scene.add(gltf.scene);
document.getElementById('load').remove();

const cutBtn = document.getElementById('cut'), roofBtn = document.getElementById('roof');
function setCut(on) { cutBtn.setAttribute('aria-pressed', on); south.forEach(o => o.visible = !on); }
function setRoof(on) { roofBtn.setAttribute('aria-pressed', on); roofs.forEach(o => { if (!(cutBtn.getAttribute('aria-pressed') === 'true' && south.includes(o))) o.visible = on; }); }
cutBtn.onclick = () => { setCut(cutBtn.getAttribute('aria-pressed') !== 'true'); setRoof(roofBtn.getAttribute('aria-pressed') === 'true'); };
roofBtn.onclick = () => setRoof(roofBtn.getAttribute('aria-pressed') !== 'true');

const viewsEl = document.getElementById('views'), cap = document.getElementById('cap');
let anim = null;
function go(key, instant) {
  const v = VIEWS[key];
  [...viewsEl.children].forEach(b => b.setAttribute('aria-pressed', b.dataset.k === key));
  cap.querySelector('h2').textContent = v.h; cap.querySelector('p').textContent = v.p;
  setCut(v.cut); setRoof(v.roof);
  camera.fov = 2 * Math.atan(10.125 / v.lens) * 180 / Math.PI; camera.updateProjectionMatrix();
  const toPos = b2t(...v.pos), toAt = b2t(...v.at);
  if (instant) { camera.position.copy(toPos); controls.target.copy(toAt); return; }
  anim = { t0: performance.now(), p0: camera.position.clone(), a0: controls.target.clone(), toPos, toAt };
}
for (const [k, v] of Object.entries(VIEWS)) {
  const b = document.createElement('button'); b.textContent = v.label; b.dataset.k = k; b.onclick = () => go(k);
  viewsEl.append(b);
}
window.saintModel = { go };

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); composer.setSize(w, h); bloom.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();
go(location.hash.slice(1) in VIEWS ? location.hash.slice(1) : 'section', true);

renderer.setAnimationLoop(() => {
  if (anim) {
    const t = Math.min(1, (performance.now() - anim.t0) / 1400), e = t * t * (3 - 2 * t);
    camera.position.lerpVectors(anim.p0, anim.toPos, e); controls.target.lerpVectors(anim.a0, anim.toAt, e);
    if (t >= 1) anim = null;
  }
  controls.update();
  composer.render();
});
