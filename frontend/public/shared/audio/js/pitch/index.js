import { PitchShifter } from "./core.js";

/** Runs on the main thread, for pages where AudioWorklet does not exist. */
function scriptNode(ctx) {
  const node = ctx.createScriptProcessor(2048, 2, 2);
  const shifter = new PitchShifter(ctx.sampleRate, 2);
  const channels = (buffer) => [buffer.getChannelData(0), buffer.getChannelData(1)];
  node.onaudioprocess = (event) => shifter.process(channels(event.inputBuffer), channels(event.outputBuffer));
  return { node, set: (semitones) => shifter.setSemitones(semitones) };
}

/**
 * AudioWorklet needs a secure context. A TV browser opening the box at
 * http://192.168.x.x has none, and that is the setup the README recommends.
 */
async function pitchNode(ctx) {
  if (!ctx.audioWorklet || typeof AudioWorkletNode === "undefined") return scriptNode(ctx);
  try {
    await ctx.audioWorklet.addModule("/shared/audio/js/pitch/worklet.js");
    const node = new AudioWorkletNode(ctx, "lov-pitch", { outputChannelCount: [2] });
    return { node, set: (semitones) => node.port.postMessage(semitones) };
  } catch (err) {
    return scriptNode(ctx);
  }
}

function route(hook) {
  const { source, gain, pitch } = hook;
  const shifted = pitch.key !== 0;
  if (shifted) pitch.unit.set(pitch.key);
  if (shifted === pitch.routed) return;
  pitch.routed = shifted;
  // The original key bypasses the shifter, so untouched songs stay untouched.
  if (shifted) {
    source.disconnect(gain);
    source.connect(pitch.unit.node);
  } else {
    source.disconnect(pitch.unit.node);
    source.connect(gain);
  }
}

/**
 * Play a hooked media element `semitones` away from its recorded key.
 * @param {BandsHook | null} hook from LovBands.hookAnalyser
 * @param {number} semitones
 */
export function setPitch(hook, semitones) {
  if (!hook || !hook.source || !hook.gain) return;
  const key = Number(semitones) || 0;
  if (!hook.pitch) {
    if (!key) return;
    hook.pitch = { key, routed: false, unit: null };
    pitchNode(hook.ctx).then((unit) => {
      unit.node.connect(hook.gain);
      hook.pitch.unit = unit;
      route(hook);
    });
    return;
  }
  hook.pitch.key = key;
  if (hook.pitch.unit) route(hook);
}
