// Original eight-bar loop, dry mono input. No samples.
function groove(audio, pulse = false) {
  const sr = audio.sampleRate,
    b = audio.createBuffer(1, 16 * sr, sr),
    out = b.getChannelData(0);
  const tau = Math.PI * 2,
    hz = (n) => 440 * 2 ** ((n - 69) / 12);
  const chords = [
    [38, 53, 57, 60, 64],
    [43, 53, 59, 62, 69],
    [36, 52, 55, 59, 62],
    [41, 52, 57, 60, 67],
  ];
  let prev = 0;
  for (let i = 0; i < out.length; i++) {
    const t = i / sr,
      k = t % 0.5,
      step = Math.floor(t * 8) % 16,
      u = t % 0.125,
      bar = Math.floor(t / 2);
    if (pulse) {
      out[i] = 0.3 * Math.sin(tau * 63 * t) * Math.min(1, k * 100, Math.max(0, (0.34 - k) * 40));
      continue;
    }
    const chord = chords[bar % 4];
    const kick = 0.52 * Math.sin(tau * (49 * k + 1.6 * (1 - Math.exp(-k * 70)))) * Math.exp(-13 * k);
    const noise = Math.random() * 2 - 1;
    const hats =
      (noise - prev) * Math.exp(-u * (step % 4 === 2 ? 35 : 95)) * (step % 4 === 2 ? 0.095 : 0.027);
    prev = noise;
    const clap = (t % 1 > 0.5 ? 1 : 0) * noise * Math.exp(-k * 26) * 0.21;
    const note = [0, null, 12, 7, null, null, 0, null, 0, null, 7, 10, null, 12, null, bar % 2 ? 7 : null][
      step
    ];
    const p = tau * hz(chord[0] + note) * u;
    const bass =
      note === null
        ? 0
        : (0.25 * Math.sin(p) + 0.085 * Math.sin(2 * p) + 0.035 * Math.sin(3 * p)) *
          Math.sin(Math.PI * u * 8) ** 0.5;
    let keys = 0;
    const a = (t + 0.25) % 0.5;
    for (let j = 1; j < 5; j++) {
      const phase = tau * hz(chord[j]) * a;
      keys +=
        0.055 *
        Math.sin(phase + 1.5 * Math.exp(-a * 14) * Math.sin(phase * 2)) *
        Math.exp(-a * 8) *
        Math.min(1, a * 180);
    }
    out[i] = kick + hats + clap + bass + keys;
  }
  return b;
}

let audio, source, buffer, analyser, bins;
export async function play() {
  audio ??= new AudioContext();
  await audio.resume();
  if (source) return;
  buffer ??= groove(audio);
  source = audio.createBufferSource();
  source.buffer = buffer;
  source.loop = true;
  analyser = audio.createAnalyser();
  analyser.fftSize = 2048;
  bins = new Uint8Array(analyser.frequencyBinCount);
  const gain = audio.createGain();
  gain.gain.value = .23;
  source.connect(analyser).connect(gain).connect(audio.destination);
  source.start();
}
export function pause() {
  source?.stop();
  source?.disconnect();
  source = null;
}
export function energy() {
  if (!source) return null;
  analyser.getByteFrequencyData(bins);
  const bin = hz => Math.round(hz * analyser.fftSize / audio.sampleRate);
  const peak = (a,b) => {
    let v = 0;
    for (let i = bin(a); i < Math.min(bin(b), bins.length); i++) v = Math.max(v, bins[i]);
    return v / 255;
  };
  return [peak(20,100),peak(7000,20000)];
}
