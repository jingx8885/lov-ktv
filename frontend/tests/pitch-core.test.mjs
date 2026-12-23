import assert from "node:assert/strict";
import { test } from "node:test";
import { PitchShifter } from "../public/shared/audio/js/pitch/core.js";

const SR = 48000;

function run(shifter, make, seconds, block = 128) {
  const total = Math.floor(SR * seconds);
  const out = [new Float32Array(total), new Float32Array(total)];
  for (let at = 0; at + block <= total; at += block) {
    const input = [0, 1].map((c) => Float32Array.from({ length: block }, (_, i) => make((at + i) / SR, c)));
    const output = [new Float32Array(block), new Float32Array(block)];
    shifter.process(input, output);
    output.forEach((ch, c) => out[c].set(ch, at));
  }
  return out;
}

/** Strength of one frequency in a settled stretch of audio. */
function level(signal, hz) {
  const from = SR;
  const n = SR;
  let re = 0;
  let im = 0;
  for (let i = 0; i < n; i += 1) {
    const w = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / n);
    re += signal[from + i] * w * Math.cos((2 * Math.PI * hz * i) / SR);
    im += signal[from + i] * w * Math.sin((2 * Math.PI * hz * i) / SR);
  }
  return (4 * Math.hypot(re, im)) / n;
}

function peakHz(signal, lo, hi) {
  let best = lo;
  let top = 0;
  for (let hz = lo; hz <= hi; hz += 0.5) {
    const v = level(signal, hz);
    if (v > top) {
      top = v;
      best = hz;
    }
  }
  return best;
}

test("every key lands on the right note at the original loudness", () => {
  for (const key of [-6, -3, -1, 1, 3, 6]) {
    const shifter = new PitchShifter(SR);
    shifter.setSemitones(key);
    const [left] = run(shifter, (t) => 0.5 * Math.sin(2 * Math.PI * 220 * t), 2.2);
    const want = 220 * 2 ** (key / 12);
    const got = peakHz(left, want - 12, want + 12);
    assert.ok(Math.abs(got - want) <= 1, `key ${key}: wanted ${want.toFixed(1)} Hz, got ${got}`);
    assert.ok(level(left, got) > 0.42, `key ${key}: level ${level(left, got).toFixed(2)}`);
  }
});

test("splices do not click", () => {
  for (const key of [-6, 6]) {
    const shifter = new PitchShifter(SR);
    shifter.setSemitones(key);
    const chord = (t) => 0.2 * (Math.sin(2 * Math.PI * 110 * t) + Math.sin(2 * Math.PI * 165 * t));
    const [left] = run(shifter, chord, 2.2);
    let jump = 0;
    for (let i = SR; i < 2 * SR; i += 1) jump = Math.max(jump, Math.abs(left[i] - left[i - 1]));
    // Steepest slope the shifted chord itself can have, with a little slack.
    const slope = (0.2 * 2 * Math.PI * (110 + 165) * 2 ** (key / 12)) / SR;
    assert.ok(jump < slope * 1.5, `key ${key}: step ${jump.toFixed(4)} vs slope ${slope.toFixed(4)}`);
  }
});

test("latency stays bounded, so lyrics keep up", () => {
  for (const key of [-6, 6]) {
    const shifter = new PitchShifter(SR);
    shifter.setSemitones(key);
    let worst = 0;
    const input = [new Float32Array(128), new Float32Array(128)];
    const output = [new Float32Array(128), new Float32Array(128)];
    for (let i = 0; i < 2000; i += 1) {
      shifter.process(input, output);
      const delay = shifter.write - shifter.read;
      worst = Math.max(worst, delay);
      assert.ok(delay > 2, "read head overtook the audio");
    }
    assert.ok(worst / SR < 0.1, `delay ${((worst / SR) * 1000).toFixed(0)} ms`);
  }
});

test("left and right stay separate, and a missing input is silence", () => {
  const shifter = new PitchShifter(SR);
  shifter.setSemitones(2);
  const [left, right] = run(shifter, (t, c) => (c ? 0 : Math.sin(2 * Math.PI * 300 * t)), 2.2);
  assert.ok(level(left, 300 * 2 ** (2 / 12)) > 0.8);
  assert.ok(right.every((v) => v === 0));
  const out = [new Float32Array(128)];
  new PitchShifter(SR).process([], out);
  assert.ok(out[0].every((v) => v === 0));
});
