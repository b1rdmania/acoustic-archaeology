import test from 'node:test';
import assert from 'node:assert/strict';
import m from '../viewer/model.json' with { type: 'json' };
import ac from '../viewer/acoustics.json' with { type: 'json' };
import { build, measure } from '../viewer/engine/garage.js';
import { filter, groups, render } from '../viewer/engine/render.js';
import { modal } from '../viewer/engine/modal.js';

const [W, H, D] = m.room.box_m,
  L = [W, D, H];
const response = (a, hz, sr) =>
  Math.hypot(
    ...[Math.sin, Math.cos].map((fn) => a.reduce((s, v, i) => s + v * fn((i * 2 * Math.PI * hz) / sr), 0)),
  );
const db = (a, b) => 20 * Math.log10(a / b);

test('1977 independent seed, all bands within 0.03 s', () => {
  const t = measure(build(m, ac));
  t.forEach((s, i) => assert.ok(Math.abs(s - m.acoustics.t60_measured.t60_s[i + 1]) < 0.03));
});
test('first treatment versus third session and Sabine', () => {
  const t = measure(build(m, ac, true));
  const crowd = measure(build(m, ac, true, 0.25));
  assert.deepEqual(
    t.map((s, i) => Math.abs(s - 1) <= ([1, 2, 3, 4].includes(i) ? 0.05 : 0.25)),
    [false, false, false, true, true, true, true],
  );
  const { A, E405 } = ac.t60_prediction.mountings;
  for (let i = 0; i < 6; i++) {
    assert.ok(t[i] > E405.t60_s[i + 1] - 0.16 && t[i] < A.t60_s[i + 1] + 0.16);
    assert.ok(crowd[i] < t[i]);
  }
});
test('placed groups and third-order Butterworth corners', () => {
  const g = groups(m, false);
  assert.deepEqual(Object.fromEntries(Object.entries(g).map(([k, v]) => [k, v.length])), {
    sub: 7,
    bass: 12,
    mid: 6,
    hi: 6,
  });
  for (const high of [false, true]) {
    const a = new Float32Array(48000);
    a[0] = 1;
    filter(a, 48000, 100, high);
    assert.ok(Math.abs(db(response(a, 100, 48000), 1) + 3.01) < 0.01);
    assert.ok(Math.abs(db(response(a, high ? 25 : 400, 48000), 1) + 36.12) < 0.05);
  }
});
test('impulse polarity delta matches Python sub_field at grid points', () => {
  const sf = ac.sub_field,
    k = sf.freqs_hz.indexOf(63),
    src = groups(m, false).sub.slice(0, 4);
  for (const j of [75, 432, 918, 1211]) {
    const rec = [0.25 + 0.5 * (j % 36), 0.25 + 0.5 * Math.floor(j / 36), 1.6];
    const a = modal(L, src, rec, 2.5, 48000, 192000);
    const horn = modal(L, [src[0]], rec, 2.5, 48000, 192000);
    const delta = db(
      response(
        a.map((v, i) => v - 2 * horn[i]),
        63,
        48000,
      ),
      response(a, 63, 48000),
    );
    const expected = (sf.maps_half_db['nw-L'][k][j] - sf.maps_half_db.all[k][j]) / 2;
    assert.ok(Math.abs(delta - expected) < 0.6, delta + ' vs ' + expected);
  }
});
test('the rendered 63 Hz polarity effect changes sign with layout', () => {
  for (const paired of [false, true]) {
    const channels = render({ m, ac, rec: [W / 2, D / 2, 1.6], sr: 48000, crowd: 0, solo: true, paired });
    assert.equal(channels.length, 4);
    for (const { ir } of channels)
      for (const a of ir) assert.ok(a.every(Number.isFinite) && a.some((v) => v !== 0));
    const level = (sign) =>
      response(
        channels[0].ir[0].map((v, i) => sign * v + channels.slice(1).reduce((s, c) => s + c.ir[0][i], 0)),
        63,
        48000,
      );
    const change = db(level(-1), level(1));
    assert.ok(paired ? change > 10 : change < -15);
  }
});

test('booth facts, placement uncertainty and DJ controls stay distinct', () => {
  assert.equal(m.booth.decks.value, 3);
  assert.equal(
    m.signal.edges.filter(([a, b]) => a.startsWith('tt') && b === 'bozak').length,
    m.booth.decks.value,
  );
  assert.equal(m.booth.suspension.value, 2);
  for (const key of ['floor_height', 'centre_x', 'offset_from_plan_top', 'width', 'depth']) {
    assert.equal(m.booth[key].state, 'unknown');
    assert.equal(m.booth[key].si.placeholder, true);
  }
  assert.deepEqual(m.signal.crossover.dj_controlled_bands, ['sub', 'hi']);
  assert.equal(m.signal.crossover.dj_gain_db, 16);
});
