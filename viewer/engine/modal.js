// Time-domain equivalent of tools/acoustics.py field(): a damped
// oscillator for each rigid-box mode. Coordinates here are width, depth, up.
const C = 343;
export function modal(L, sources, rec, t60, sr, n) {
  const rate = 512,
    decay = 6.91 / t60;
  const step = Math.exp(-decay / rate);
  const low = new Float64Array(Math.ceil((n * rate) / sr) + 16);
  const volume = L[0] * L[1] * L[2];
  const limit = L.map((l) => Math.floor((2 * l * 160) / C));
  for (let x = 0; x <= limit[0]; x++)
    for (let y = 0; y <= limit[1]; y++)
      for (let z = 0; z <= limit[2]; z++) {
        const k = [x, y, z].map((v, i) => (Math.PI * v) / L[i]);
        const omega = C * Math.hypot(...k);
        if (!omega || omega > 320 * Math.PI) continue;
        const shape = (p) => Math.cos(k[0] * p[0]) * Math.cos(k[1] * p[1]) * Math.cos(k[2] * p[2]);
        const eps = (x ? 2 : 1) * (y ? 2 : 1) * (z ? 2 : 1);
        const weight = (eps * shape(rec) * sources.reduce((s, p) => s + shape(p), 0)) / volume;
        const w = Math.sqrt(omega ** 2 - decay ** 2);
        const a = 2 * step * Math.cos(w / rate),
          b = step * step;
        let last = 0,
          v = (weight * Math.sin(w / rate) * step) / w;
        for (let i = 1; i < low.length; i++) {
          low[i] += v;
          const next = a * v - b * last;
          last = v;
          v = next;
        }
      }
  // Windowed sinc resampling. Convert the continuous Green function
  // to sampled pressure, with a fixed reference octave for Voicer's IR.
  const gain = (C * C * Math.sqrt((4 * Math.PI * sr) / 100)) / sr;
  const out = new Float32Array(n);
  const kernel = Float64Array.from({ length: 8193 }, (_, i) => {
    const t = (Math.PI * i) / 1024;
    return i ? ((Math.sin(t) / t) * (1 + Math.cos(t / 8))) / 2 : 1;
  });
  for (let i = 0; i < n; i++) {
    const t = (i * rate) / sr,
      j = Math.floor(t);
    let sum = 0;
    for (let h = Math.max(0, j - 7); h <= j + 8; h++)
      sum += low[h] * kernel[Math.round(Math.abs(t - h) * 1024)];
    out[i] = sum * gain;
  }
  return out;
}
