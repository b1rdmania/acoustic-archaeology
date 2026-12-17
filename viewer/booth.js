import * as THREE from 'three';

// Fig. 9 and Fig. 5 establish the equipment. All dimensions, finishes,
// knob positions and the balcony location below are unknown placeholders.
export function makeBooth(scene, pickables, L, data) {
  const root = new THREE.Group(),
    panel = new THREE.Group(),
    spinners = [];
  const z = -L / 2 + data.offset_from_plan_top.si.value;
  root.position.set(data.centre_x.si.value, data.floor_height.si.value, z);
  scene.add(root);
  const dark = 0x202224,
    steel = 0x888b8b,
    cream = 0xe5d9bd,
    amber = 0xff8855;
  function part(parent, id, geo, x, y, z, color) {
    const obj = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.58 }));
    obj.position.set(x, y, z);
    parent.add(obj);
    obj.userData.id = 'booth:' + id;
    pickables.push(obj);
    return obj;
  }
  function box(parent, id, x, y, z, w, h, d, color) {
    return part(parent, id, new THREE.BoxGeometry(w, h, d), x, y, z, color);
  }
  function disc(parent, id, x, y, z, r, h, c) {
    return part(parent, id, new THREE.CylinderGeometry(r, r, h, 48), x, y, z, c);
  }
  scene.add(new THREE.HemisphereLight(0xfffce8, 0x81879b, 1.6));
  const light = new THREE.DirectionalLight(0xffedd4, 2);
  light.position.set(-2, 5, -3);
  scene.add(light);
  box(root, 'console', 0, -0.05, -0.25, data.width.si.value, 0.1, data.depth.si.value, dark);
  box(root, 'console', 0, 0.45, 0.39, 2.5, 0.9, 0.65, 0x694638);
  box(root, 'console', 0, 0.92, 0.39, 2.54, 0.06, 0.68, cream);
  for (let j = 0; j < data.decks.value; j++) {
    const x = (j - 1) * 0.78,
      id = 'tt' + (j + 1);
    box(root, id, x, 0.973, 0.36, 0.68, 0.055, 0.54, dark);
    disc(root, id, x, 1.013, 0.36, 0.218, 0.028, steel);
    disc(root, id, x, 1.03, 0.36, 0.2, 0.01, 0x101111);
    for (let i = 0; i < 7; i++) {
      const ring = part(
        root,
        id,
        new THREE.RingGeometry(0.082 + i * 0.016, 0.083 + i * 0.016, 72),
        x,
        1.036,
        0.36,
        0x404040,
      );
      ring.rotation.x = -Math.PI / 2;
    }
    const label = disc(root, id, x, 1.037, 0.36, 0.066, 0.008, [amber, cream, 0x71becd][j]);
    box(label, id, 0.029, 0.005, 0, 0.034, 0.002, 0.009, 0x242424);
    spinners.push(label);
    disc(root, id, x, 1.05, 0.36, 0.005, 0.024, steel);
    disc(root, id, x - 0.265, 1.036, 0.53, 0.039, 0.07, steel);
    box(root, id, x - 0.208, 1.076, 0.43, 0.012, 0.012, 0.248, cream).rotation.y = -0.52;
    box(root, id, x - 0.144, 1.067, 0.32, 0.025, 0.024, 0.04, steel);
    disc(root, id, x + 0.265, 1.012, 0.17, 0.025, 0.023, amber);
  }
  panel.position.set(0, 0.957, 0.048);
  root.add(panel);
  box(panel, 'console', 0, 0, -0.205, 2.54, 0.033, 0.41, cream);
  const ids = ['special-xover', 'prog-eq', 'bozak', 'switches', 'acousticomputer'];
  ids.forEach((id, j) => {
    const x = (j - 2) * 0.49;
    box(panel, id, x, 0.022, -0.2, 0.47, 0.016, 0.35, dark);
    for (let k = 0; k < 7; k++) {
      const a = x + (k - 3) * 0.059;
      if (j === 1) {
        box(panel, id, a, 0.033, -0.21, 0.007, 0.005, 0.22, steel);
        box(panel, id, a, 0.047, -0.21 + 0.045 * Math.cos(k), 0.04, 0.021, 0.018, cream);
      } else {
        for (const b of [-0.105, -0.222]) {
          disc(panel, id, a, 0.05, b, 0.021, 0.04, 0x66676a);
          box(panel, id, a, 0.072, b + 0.01, 0.003, 0.003, 0.015, cream);
        }
      }
      box(panel, id, a, 0.035, -0.334, 0.029, 0.008, 0.014, k % 3 === 0 ? amber : cream);
    }
  });
  // Paired bays with an open-reel machine on the upper left as seen from the front.
  for (const x of [-2.25, -1.65]) {
    box(root, 'rack', x, 0.99, 0.27, 0.59, 1.98, 0.62, dark);
    for (let k = 0; k < 10; k++) {
      const y = 0.11 + 0.193 * k;
      box(root, 'rack', x, y, -0.05, 0.54, 0.18, 0.028, k % 3 ? 0x353638 : steel);
      for (let j = -4; j <= 4; j++) box(root, 'rack', x + j * 0.04, y, -0.067, 0.012, 0.094, 0.009, 0x111111);
      box(root, 'rack', x + 0.22, y, -0.07, 0.016, 0.015, 0.008, amber);
    }
  }
  box(root, 'tape1', -1.65, 1.62, -0.09, 0.55, 0.5, 0.04, steel);
  for (const x of [-1.78, -1.52]) {
    const reel = disc(root, 'tape1', x, 1.69, -0.128, 0.124, 0.03, cream);
    reel.rotation.x = -Math.PI / 2;
    for (let k = 0; k < 3; k++)
      disc(
        reel,
        'tape1',
        0.071 * Math.cos(k * 2.094),
        0.017,
        0.071 * Math.sin(k * 2.094),
        0.031,
        0.006,
        dark,
      );
  }
  for (const x of [-1.03, 1.03]) {
    box(root, 'mon-xover', x, 1.235, 0.82, 0.4, 0.56, 0.24, dark);
    for (const [y, r, id] of [
      [1.15, 0.144, 'mon-bass'],
      [1.4, 0.062, 'mon-hi'],
    ])
      disc(root, id, x, y, 0.692, r, 0.025, steel).rotation.x = -Math.PI / 2;
  }
  let tilt = 26;
  return {
    root,
    ear: [root.position.x, z - 0.62, root.position.y + 1.6, Math.PI],
    z,
    highlight(id) {
      root.traverse((o) => {
        if (o.material)
          o.material.emissive.set(id === o.userData.id && id !== 'booth:console' ? 0x63321c : 0);
      });
    },
    setTilt(v) {
      tilt = v;
    },
    get tilt() {
      return tilt;
    },
    update(dt, playing) {
      panel.rotation.x += ((-tilt * Math.PI) / 180 - panel.rotation.x) * (1 - Math.exp(-5 * dt));
      if (playing) spinners[0].rotation.y -= (dt * Math.PI * 10) / 9;
    },
  };
}
