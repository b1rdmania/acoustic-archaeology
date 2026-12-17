import { trace, decay, BANDS } from './acoustics.js';

// Inferred effective concrete losses fitted by tools/calibrate.mjs (Fig. 7).
export const CALIB = [0.109381, 0.089413, 0.082365, 0.074567, 0.075999, 0.074171, 0.038686];

export function build(model, ac, treated = false, crowd = 0, concrete = CALIB) {
  const [res, H, depth] = model.room.box_m;
  const { A, E405 } = ac.t60_prediction.mountings;
  // Unknown distribution. Upper two metres of long walls, remaining
  // equivalent board area distributed over the ceiling as suspended Vs.
  const area = ((A.area_ft2 + E405.area_ft2) / 2) * 0.3048 ** 2;
  const coverage = (area - 4 * depth) / (res * depth);
  const mix = (mount, fraction) =>
    concrete.map(
      (v, i) => v + (treated ? fraction : 0) * (Math.min(1, mount.alpha[i + 1] ?? mount.alpha[i]) - v),
    );
  return {
    nx: 1,
    ny: 1,
    res,
    depth,
    y0: 0,
    f: [0],
    h: [H],
    ceil: [1],
    flo: [0],
    crowdLoss: crowd / (4 * H),
    panelHeight: H - 2,
    materials: [concrete, mix(E405, coverage), mix(A, 1)],
  };
}

export function measure(room, seed = 91) {
  const r = trace(room, [2, 3, 1], [room.res / 2, room.depth / 2, 1.6], {
    rays: 6000,
    maxTime: 4,
    seed,
    radius: 1,
  });
  const d = decay(r);
  return BANDS.map((f) => d[f].T30);
}
