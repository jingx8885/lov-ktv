import { PitchShifter } from "./core.js";

class LovPitch extends AudioWorkletProcessor {
  constructor() {
    super();
    this.shifter = new PitchShifter(sampleRate, 2);
    this.port.onmessage = (event) => this.shifter.setSemitones(event.data);
  }

  process(inputs, outputs) {
    this.shifter.process(inputs[0], outputs[0]);
    return true;
  }
}

registerProcessor("lov-pitch", LovPitch);
