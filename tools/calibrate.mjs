import { readFileSync } from 'node:fs';
import { build, measure, CALIB } from '../viewer/engine/garage.js';
import { BANDS } from '../viewer/engine/acoustics.js';
const load = (name) => JSON.parse(readFileSync(new URL('../viewer/' + name + '.json', import.meta.url)));
const m = load('model'),
  ac = load('acoustics');
const target = m.acoustics.t60_measured.t60_s.slice(1);
let alpha = CALIB.slice();
if (process.argv.includes('--fit')) {
  for (let k = 0; k < 5; k++) {
    const t = measure(build(m, ac, false, 0, alpha), 17);
    alpha = alpha.map((a, i) => Math.max(0, a + 0.25 * (1 / target[i] - 1 / t[i])));
  }
  console.log(alpha);
}
const empty = measure(build(m, ac, false, 0, alpha)),
  treated = measure(build(m, ac, true, 0, alpha));
console.table(
  BANDS.map((Hz, i) => ({
    Hz,
    target: target[i],
    empty: empty[i].toFixed(3),
    error: (empty[i] - target[i]).toFixed(3),
    treated: treated[i].toFixed(3),
    pass: Math.abs(treated[i] - 1) <= (Hz >= 250 && Hz <= 2000 ? 0.05 : 0.25),
  })),
);
