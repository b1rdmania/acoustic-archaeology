import { instruments } from './listening.js';
import { groups } from './engine/render.js';
const $ = (id) => document.getElementById(id);
export const colours = { sub: '#ff4069', bass: '#ff974d', mid: '#61dbef', hi: '#d4abff' };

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

export function player(m, ac, walk, moveLayout, boothEar) {
  const [W, H, D] = m.room.box_m;
  const audio = new AudioContext({ sampleRate: 48000 });
  const bus = audio.createGain(),
    master = audio.createGain(),
    limiter = audio.createDynamicsCompressor();
  // Keep the record's L/R channels intact. Only the historical model
  // takes a mono send. Its raw level is about +20 dB at floor centre.
  bus.channelCountMode = 'explicit';
  bus.channelCount = 1;
  const dry = audio.createGain(), roomBus = audio.createGain();
  const ambience = audio.createGain(), raw = audio.createGain();
  const cut = audio.createBiquadFilter();
  cut.type = 'highpass';
  cut.frequency.value = 230;
  cut.Q.value = -3;
  dry.connect(master);
  roomBus.connect(cut).connect(ambience).connect(master);
  roomBus.connect(raw).connect(master);
  dry.gain.value = 1;
  ambience.gain.value = raw.gain.value = 0;
  function monitor() {
    const mode = $('monitor').value;
    const ramp = (node, value) => node.gain.setTargetAtTime(value, audio.currentTime, .025);
    ramp(dry, mode === 'model' ? 0 : 1);
    ramp(ambience, mode === 'blend' ? .025 : 0);
    ramp(raw, mode === 'model' ? .1 : 0);
  }
  monitor();
  limiter.threshold.value = -1;
  limiter.knee.value = 0;
  limiter.ratio.value = 18;
  master.connect(limiter).connect(audio.destination);
  const drawMeters = instruments(audio, limiter);
  const volume = () =>
    master.gain.setTargetAtTime((+$('volume').value / 100) ** 2, audio.currentTime, 0.015);
  master.gain.value = 0;
  volume();
  $('volume').oninput = volume;
  const bands = m.signal.crossover.bands_hz,
    meters = {},
    levels = {};
  const boost = { sub: 0, hi: 0 };
  const scale = (b) => 10 ** ((boost[b] || 0) / 20);
  function setBoost(b, value) {
    $('monitor').value = 'model';
    monitor();
    boost[b] = Math.min(m.signal.crossover.dj_gain_db, Math.max(0, value));
    mix();
  }
  let solo = '',
    way = '',
    worker,
    channels = [],
    output,
    source,
    offset = 0,
    startTime = 0,
    playing = false,
    loading = false,
    buffer;
  const paired = () => $('layout').selectedIndex === 1;
  let rec = [W / 2, D / 2, 1.6],
    positions = groups(m, false),
    byId = new Map();
  const allowed = (id, band) => (!solo || id === solo) && (!way || way === band);
  function status() {
    $('status').textContent =
      (loading ? 'Tracing room… · ' : '') +
      $('seat').value +
      ' · ' +
      (solo || way.toUpperCase() || 'All speakers') +
      (paired() ? ' · Paired hypothesis' : ' · Fig. 4') +
      ($('reverse').checked ? ' · NW reversed' : '') +
      ' · Select a cabinet to inspect or solo';
  }
  for (const band of ['sub', 'bass', 'mid', 'hi']) {
    const [lo, hi] = bands[band],
      btn = document.createElement('button');
    btn.innerHTML = band + ' <i></i>';
    btn.style.setProperty('--tone', colours[band]);
    btn.title = 'Solo ' + lo + '–' + hi + ' Hz';
    btn.onclick = () => isolate('', way === band ? '' : band);
    $('ways').append(btn);
    // Meter the input in each printed passband. Listening uses the
    // exact third-order Butterworth response baked into each IR.
    const analyzer = audio.createAnalyser();
    analyzer.fftSize = 1024;
    let node = bus;
    for (const [type, f] of [
      ['highpass', lo],
      ['lowpass', hi],
    ]) {
      const section = audio.createBiquadFilter();
      section.type = type;
      section.frequency.value = f;
      section.Q.value = -3;
      node.connect(section);
      node = section;
    }
    node.connect(analyzer);
    meters[band] = { btn, bar: btn.firstElementChild, analyzer, data: new Float32Array(1024) };
    levels[band] = 0;
  }
  function mix() {
    status();
    for (const [b, v] of Object.entries(meters)) v.btn.setAttribute('aria-pressed', way === b);
    if (!channels.length) return;
    const ir = audio.createBuffer(2, channels[0].ir[0].length, audio.sampleRate);
    for (const c of channels)
      if (allowed(c.id, c.band)) {
        const sign = scale(c.band) * (c.id === 'nw-L' && $('reverse').checked ? -1 : 1);
        for (let e = 0; e < 2; e++) {
          const dst = ir.getChannelData(e),
            src = c.ir[e];
          for (let i = 0; i < src.length; i++) dst[i] += sign * src[i];
        }
      }
    const conv = audio.createConvolver(),
      gain = audio.createGain();
    conv.normalize = false;
    conv.buffer = ir;
    gain.gain.value = 0;
    bus.connect(conv).connect(gain).connect(roomBus);
    gain.gain.setTargetAtTime(1, audio.currentTime, 0.018);
    const old = output;
    if (old) {
      old.gain.gain.setTargetAtTime(0, audio.currentTime, 0.018);
      setTimeout(() => {
        bus.disconnect(old.conv);
        old.conv.disconnect();
        old.gain.disconnect();
      }, 180);
    }
    output = { conv, gain };
  }
  let beforeSolo;
  function isolate(id = '', band = '') {
    if (id || band) {
      beforeSolo ??= $('monitor').value;
      $('monitor').value = 'model';
    } else if (beforeSolo) {
      $('monitor').value = beforeSolo;
      beforeSolo = null;
    }
    monitor();
    solo = id;
    way = band;
    mix();
  }
  $('all').onclick = () => isolate();
  $('monitor').onchange = () => {
    beforeSolo = null;
    if (solo || way) isolate();
    else monitor();
  };
  $('reverse').onchange = () => {
    $('monitor').value = 'model';
    monitor();
    mix();
  };
  function rebuild() {
    worker?.terminate();
    loading = true;
    const [x, z, y, yaw] = [[0, 0, 1.6, 0], [0, D / 2 - 4, 1.6, 0], boothEar, walk()][
      $('seat').selectedIndex
    ];
    rec = [x + W / 2, z + D / 2, y];
    positions = groups(m, paired());
    byId = new Map();
    for (const [band, list] of Object.entries(positions))
      for (const p of list) {
        if (!byId.has(p.id)) byId.set(p.id, []);
        byId.get(p.id).push({ band, p });
      }
    moveLayout(positions.sub, rec);
    worker = new Worker('./engine/trace-worker.js', { type: 'module' });
    worker.onmessage = ({ data }) => {
      channels = data;
      loading = false;
      mix();
      document.dispatchEvent(new Event('response-ready'));
      worker.terminate();
      if (playing && !source) start();
    };
    worker.onerror = () => {
      $('status').textContent = 'Trace failed. Change the room to retry.';
    };
    worker.postMessage({
      m,
      ac: { t60_prediction: ac.t60_prediction },
      paired: paired(),
      treated: !!$('room').selectedIndex,
      crowd: +$('crowd').value,
      rec,
      sr: audio.sampleRate,
      left: [-Math.cos(yaw), Math.sin(yaw), 0],
    });
    status();
  }
  function start() {
    if (!output && $('monitor').value === 'model') return;
    buffer ??= groove(audio);
    source = audio.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.connect(dry);
    source.connect(bus);
    source.start(0, offset);
    startTime = audio.currentTime;
  }
  function play() {
    audio.resume();
    playing = !playing;
    if (playing) start();
    else if (source) {
      offset = (offset + audio.currentTime - startTime) % buffer.duration;
      source.stop();
      source = null;
    }
    $('play').textContent = playing ? 'Ⅱ Pause' : '▶ Play';
  }
  $('play').onclick = play;
  function replace(b) {
    source?.stop();
    source = null;
    offset = 0;
    buffer = b;
    if (playing) start();
  }
  $('load').onclick = () => $('file').click();
  $('track').onchange = () => {
    if ($('track').selectedIndex === 2) {
      replace(recording);
      return;
    }
    replace(groove(audio, $('track').selectedIndex === 1));
  };
  let recording;
  async function loadRecording(file, title) {
    const b = await audio.decodeAudioData(await file.arrayBuffer());
    recording = b;
    $('track').options[2].disabled = false;
    $('track').options[2].textContent = title;
    $('track').selectedIndex = 2;
    replace(recording);
  }
  $('file').onchange = async () => {
    const f = $('file').files[0];
    if (!f) return;
    try {
      await loadRecording(f, f.name);
    } catch {
      $('status').textContent = 'Could not read that recording. Try WAV or MP3.';
    }
  };

  // Optional local pressing. Public builds never request private audio.
  async function localDefault() {
    if (!['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname)) return;
    const controls = [$('play'), $('track'), $('load')];
    controls.forEach((el) => (el.disabled = true));
    $('play').textContent = 'Loading…';
    try {
      const title = await fetch('_private/default.txt', { cache: 'no-store' });
      if (!title.ok) return;
      const track = await fetch('_private/default.mp3', { cache: 'no-store' });
      if (!track.ok) return;
      await loadRecording(track, (await title.text()).trim());
    } catch {
      console.warn('Local recording unavailable. Using the built-in loop.');
    } finally {
      controls.forEach((el) => (el.disabled = false));
      $('play').textContent = '▶ Play';
    }
  }
  localDefault();
  $('settings').onclick = () => {
    const el = $('roomSettings');
    el.hidden = !el.hidden;
    $('settings').setAttribute('aria-expanded', !el.hidden);
    $('settings').textContent = el.hidden ? 'Room +' : 'Room −';
  };
  for (const id of ['seat', 'layout', 'room', 'crowd']) $(id).onchange = rebuild;
  $('crowd').oninput = () => ($('amount').value = (+$('crowd').value).toFixed(2));
  function seat(i) {
    $('seat').selectedIndex = i;
    rebuild();
  }
  function frame() {
    drawMeters();
    for (const [b, { analyzer, data, bar }] of Object.entries(meters)) {
      analyzer.getFloatTimeDomainData(data);
      let power = 0;
      for (const v of data) power += v * v;
      const level = Math.min(
        1,
        Math.sqrt(power / data.length) * scale(b) * { sub: 6, bass: 5, mid: 18, hi: 30 }[b],
      );
      levels[b] = Math.max(level, levels[b] * 0.84);
      bar.style.transform = 'scaleX(' + levels[b] + ')';
    }
  }
  function feeds(id) {
    return byId.get(id) ?? [];
  }
  function intensity(id) {
    return Math.max(0, ...feeds(id).map(({ band }) => (allowed(id, band) ? levels[band] : 0)));
  }
  rebuild();
  function plot(canvas, id) {
    if (canvas) responsePlot(canvas, loading ? [] : channels.filter((c) => c.id === id), audio.sampleRate);
  }
  return {
    frame,
    feeds,
    isolate,
    intensity,
    seat,
    plot,
    boost,
    setBoost,
    get rec() {
      return rec;
    },
    get playing() {
      return !!source;
    },
    get solo() {
      return solo;
    },
  };
}

// Goertzel samples the rendered left-ear IR at log-spaced frequencies.
// All ways share a peak reference. Absolute SPL is unknown.
export function responsePlot(canvas, channels, sr) {
  const ctx = canvas.getContext('2d');
  const x = (f) => 38 + (640 * Math.log10(f / 20)) / 3;
  ctx.clearRect(0, 0, 700, 210);
  ctx.font = '20px monospace';
  ctx.fillStyle = '#aaa';
  ctx.strokeStyle = '#353535';
  if (!channels.length) {
    ctx.fillText('Tracing…', 38, 86);
    return;
  }
  const curves = channels.map(({ band, ir }) => {
    const values = Array.from({ length: 161 }, (_, i) => {
      const c = 2 * Math.cos((2 * Math.PI * 20 * 1000 ** (i / 160)) / sr);
      let a = 0,
        b = 0;
      for (const v of ir[0]) {
        const y = v + c * a - b;
        b = a;
        a = y;
      }
      return 10 * Math.log10(a * a + b * b - c * a * b + 1e-18);
    });
    return { band, values };
  });
  const peak = Math.max(...curves.flatMap((c) => c.values));
  for (const f of [20, 100, 1000, 10000]) {
    ctx.fillText(f < 1000 ? f : f / 1000 + 'k', x(f), 202);
    ctx.fillRect(x(f), 12, 1, 160);
  }
  for (const db of [0, 20, 40, 60]) {
    const y = 14 + db * 2.6;
    ctx.fillText(db ? '-' + db : '0', 0, y + 5);
    ctx.fillRect(38, y, 640, 1);
  }
  for (const { band, values } of curves) {
    ctx.lineWidth = 3;
    ctx.strokeStyle = colours[band];
    ctx.beginPath();
    values.forEach((v, i) => ctx.lineTo(38 + 4 * i, 14 + 2.6 * Math.min(60, peak - v)));
    ctx.stroke();
  }
}
