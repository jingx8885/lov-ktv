/**
 * Real-time key change: pitch moves, tempo does not.
 *
 * Audio is written into a ring at normal speed and read back `ratio` times
 * faster or slower, which is what changes the pitch. The read head therefore
 * drifts away from the write head; before it runs out of room it jumps back
 * into range. The landing spot is chosen by waveform correlation and joined
 * with a crossfade, so the jump lines up with the music instead of clicking.
 *
 * Pure DSP with no Web Audio types: the AudioWorklet, the main-thread
 * fallback and the unit tests all run this same class.
 */
export class PitchShifter {
  constructor(sampleRate, channels = 2) {
    const ms = (n) => Math.round((sampleRate * n) / 1000);
    this.channels = channels;
    this.size = 1 << Math.ceil(Math.log2(ms(250)));
    this.mask = this.size - 1;
    this.ring = Array.from({ length: channels }, () => new Float32Array(this.size));
    this.fade = ms(12);
    this.jump = ms(40);
    // Reaches one full period either way at ~50 Hz, so bass notes still align.
    this.search = ms(10);
    // Closest the read head may get to the write head: a whole crossfade at
    // the fastest ratio, plus the samples interpolation looks ahead to.
    this.near = Math.ceil(this.fade * 1.5) + 8;
    this.far = this.near + this.jump + this.search;
    this.setSemitones(0);
    this.reset();
  }

  setSemitones(semitones) {
    this.ratio = Math.pow(2, (Number(semitones) || 0) / 12);
  }

  reset() {
    this.ring.forEach((ch) => ch.fill(0));
    this.write = this.size;
    this.read = this.write - (this.near + this.jump);
    this.old = 0;
    this.left = 0;
  }

  /** Cubic read, so fast ratios do not dull or alias the top end. */
  sample(ch, pos) {
    const i = Math.floor(pos);
    const f = pos - i;
    const m = this.mask;
    const a = ch[(i - 1) & m];
    const b = ch[i & m];
    const c = ch[(i + 1) & m];
    const d = ch[(i + 2) & m];
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)));
  }

  /** How alike the audio at two ring positions sounds, 1 = identical. */
  likeness(from, to, step) {
    const m = this.mask;
    let cross = 0;
    let ea = 1e-9;
    let eb = 1e-9;
    for (const ch of this.ring) {
      for (let i = 0; i < this.fade; i += step) {
        const a = ch[(from + i) & m];
        const b = ch[(to + i) & m];
        cross += a * b;
        ea += a * a;
        eb += b * b;
      }
    }
    return cross / Math.sqrt(ea * eb);
  }

  /** Move the read head by about `offset`, landing where the waveform matches. */
  splice(offset) {
    const from = Math.floor(this.read);
    const target = from + offset;
    let best = target;
    let score = -Infinity;
    const scan = (lo, hi, step, grain) => {
      for (let to = lo; to <= hi; to += step) {
        const s = this.likeness(from, to, grain);
        if (s > score) {
          score = s;
          best = to;
        }
      }
    };
    scan(target - this.search, target + this.search, 4, 4);
    const rough = best;
    scan(rough - 3, rough + 3, 1, 2);
    this.old = this.read;
    this.read = best + (this.read - from);
    this.left = this.fade;
  }

  /** @param {Float32Array[]} input @param {Float32Array[]} output */
  process(input, output) {
    const frames = output[0].length;
    const m = this.mask;
    for (let n = 0; n < frames; n += 1) {
      for (let c = 0; c < this.channels; c += 1) {
        const src = input[c] || input[0];
        this.ring[c][this.write & m] = src ? src[n] : 0;
      }
      this.write += 1;
      if (!this.left) {
        const delay = this.write - this.read;
        if (delay < this.near) this.splice(-this.jump);
        else if (delay > this.far) this.splice(this.jump);
      }
      // Equal-gain fade: the two sides are aligned, so they add coherently.
      const mix = this.left ? this.left / this.fade : 0;
      for (let c = 0; c < output.length; c += 1) {
        const ch = this.ring[c] || this.ring[0];
        let v = this.sample(ch, this.read);
        if (mix) v += (this.sample(ch, this.old) - v) * mix;
        output[c][n] = v;
      }
      this.read += this.ratio;
      if (this.left) {
        this.old += this.ratio;
        this.left -= 1;
      }
    }
  }
}
