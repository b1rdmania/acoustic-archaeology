import { build } from './garage.js';
import { trace } from './acoustics.js';
import { binauralIR } from './auralize.js';
import { modal } from './modal.js';

// Bilinear Butterworth section. Order 3 = one real pole and a Q=1 pair.
// Two Q=1/sqrt(2) sections make the complementary LR4 pressure split.
export function filter(samples, sr, hz, high, order = 3) {
  if (hz >= sr / 2) return high ? samples.fill(0) : samples;
  const k = Math.tan((Math.PI * hz) / sr);
  for (const q of order === 3 ? [0, 1] : [Math.SQRT1_2, Math.SQRT1_2]) {
    const d = q ? 1 + k / q + k * k : 1 + k;
    const b = (high ? 1 : q ? k * k : k) / d,
      b1 = (q ? 2 : 1) * (high ? -b : b),
      b2 = q ? b : 0;
    const a1 = (q ? 2 * (k * k - 1) : k - 1) / d,
      a2 = q ? (1 - k / q + k * k) / d : 0;
    let u = 0,
      v = 0;
    for (let i = 0; i < samples.length; i++) {
      const x = samples[i],
        y = b * x + u;
      u = b1 * x - a1 * y + v;
      v = b2 * x - a2 * y;
      samples[i] = y;
    }
  }
  return samples;
}

export function groups(m, paired) {
  const [W, , D] = m.room.box_m;
  const groups = {};
  const bands = { ...m.signal.edge_bands };
  for (const [from, to] of m.signal.edges) {
    bands[to] = bands['special-xover>' + to] ?? bands[from];
  }
  for (const item of m.instances) {
    const ways = new Set(
      m.signal.nodes.filter((n) => n.equipment === item.equipment).map((n) => bands[n.id]),
    );
    for (const band of ways) {
      const [x, y, z] = item.position;
      const height = item.equipment === 'levan' ? 0.55 : y || item.size[1] * (band === 'mid' ? 0.85 : 0.5);
      const list = (groups[band] ??= []);
      const p = [x + W / 2, z + D / 2, height];
      if (paired && item.equipment === 'levan') {
        const [a, b] = [
          [0.9, 1.02],
          [2.2, 1.02],
          [1.07, 21.29],
          [2.37, 21.29],
        ][list.length];
        p[0] = a;
        p[1] = b;
      }
      p.id = item.id;
      list.push(p);
    }
  }
  return groups;
}

export function render({ m, ac, paired, treated, crowd, rec, sr, solo = false, left = [-1, 0, 0] }) {
  const room = build(m, ac, treated, crowd);
  const duration = treated ? 2.6 : 4,
    n = Math.ceil(duration * sr);
  const L = [room.res, room.depth, room.h[0]];
  const t60 = 1 / (1 / (treated ? 2.035 : 2.5) + crowd / (0.161 * L[2]));

  const channels = [];
  let seed = 101;
  for (const [band, points] of Object.entries(groups(m, paired))) {
    if (solo && band !== 'sub') continue;
    const [lo, hi] = m.signal.crossover.bands_hz[band];
    for (const src of points) {
      if (solo && !src.id.endsWith('-L')) continue;
      const r = trace(room, src, rec, {
        rays: 450,
        maxTime: duration,
        skipDirect: true,
        radius: 1,
        seed: ++seed,
      });
      const sum = binauralIR(r, { sr, src, rec, left, seed });
      const bass = lo < 125 ? filter(modal(L, [src], rec, t60, sr, n), sr, 100, false, 4) : null;
      for (const a of sum) {
        filter(a, sr, 100, true, 4);
        if (bass) for (let i = 0; i < n; i++) a[i] += bass[i];
        filter(filter(a, sr, lo, true), sr, hi, false);
      }
      channels.push({ id: src.id, band, ir: sum });
    }
  }
  return channels;
}
