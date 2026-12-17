import * as THREE from 'three';

// Schematic overlays only. No reconstructed fold, throat or baffle dimensions.
export function cabinetLines(i) {
  const [w, h, d] = i.size,
    pts = [],
    z = d / 2 + 0.008;
  function edge(x, y, a, b) {
    pts.push(x * w, y * h, z, a * w, b * h, z);
  }
  function frame(x, y, a, b) {
    edge(x, y, a, y);
    edge(a, y, a, b);
    edge(a, b, x, b);
    edge(x, b, x, y);
  }
  function ring(cx, cy, r) {
    for (let j = 0; j < 32; j++) {
      const t = (j * Math.PI) / 16,
        u = t + Math.PI / 16;
      pts.push(
        cx * w + r * Math.cos(t),
        cy * h + r * Math.sin(t),
        z,
        cx * w + r * Math.cos(u),
        cy * h + r * Math.sin(u),
        z,
      );
    }
  }
  if (i.equipment === 'tweeter-array') return pts;
  frame(-0.48, 0.025, 0.48, 0.975);
  if (i.equipment === 'ultima') {
    for (const a of [0.44, 0.72]) edge(-0.48, a, 0.48, a);
    for (const a of [-0.28, 0.28]) ring(a, 0.57, 0.1);
    for (let j = 0; j < 6; j++) edge(-0.38, 0.76 + j * 0.034, 0.38, 0.76 + j * 0.034);
  }
  if (i.equipment === 'waldorf') {
    for (let j = 0; j < 6; j++) edge(-0.37, 0.78 + j * 0.032, 0.37, 0.78 + j * 0.032);
    ring(0, 0.54, 0.1905);
    ring(0, 0.54, 0.08);
  }
  if (i.equipment === 'levan' || i.equipment === 'klipsch') {
    for (const a of i.equipment === 'levan' ? [-0.24, 0.24] : [0]) {
      ring(a, 0.5, 0.2286);
      ring(a, 0.5, 0.09);
    }
    if (i.equipment === 'levan') edge(0, 0, 0, 1);
  }
  return pts;
}
