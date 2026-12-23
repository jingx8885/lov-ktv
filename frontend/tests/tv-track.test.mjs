import assert from "node:assert/strict";
import { test } from "node:test";

class FakeAudio {
  constructor() {
    this.attrs = {};
    this.dataset = {};
    this.currentSrc = "";
    this.currentTime = 0;
    this.paused = true;
    this.loads = 0;
  }
  getAttribute(name) {
    return this.attrs[name] ?? null;
  }
  removeAttribute(name) {
    delete this.attrs[name];
  }
  set src(value) {
    this.attrs.src = value;
  }
  get src() {
    return this.attrs.src || "";
  }
  load() {
    // Browsers leave currentSrc alone when the element is emptied.
    if (this.attrs.src) this.currentSrc = "http://tv.local" + this.attrs.src;
    this.currentTime = 0;
    this.loads += 1;
  }
  pause() {
    this.paused = true;
  }
  addEventListener() {}
}

const audio = new FakeAudio();
globalThis.window = globalThis;
// The TV opens a channel at import; an open one keeps Node from exiting.
delete globalThis.BroadcastChannel;
globalThis.location = { search: "", pathname: "/tv.html", href: "http://tv.local/tv.html" };
globalThis.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.document = {
  getElementById: (id) => (id === "karaoke" ? audio : null),
  addEventListener() {},
  body: { classList: { toggle() {}, contains: () => false } }
};

const { ensureActiveTrack, elementSongId } = await import("../public/tv/playback/js/media/mix.js");
const { srcHasSong, wantsResume } = await import("../public/tv/playback/js/runtime/tick.js");
const { nextUp } = await import("../public/tv/playback/js/runtime/state.js");

test("a cleared element is empty even though currentSrc still names the song", () => {
  assert.equal(ensureActiveTrack("song1"), true);
  assert.equal(ensureActiveTrack("song1"), false, "the song on stage must not restart");
  assert.equal(srcHasSong(audio, "song1"), true);

  audio.removeAttribute("src");
  audio.load();
  audio.paused = false;
  assert.match(audio.currentSrc, /song1/);
  assert.equal(srcHasSong(audio, "song1"), false);
  assert.equal(elementSongId(audio), "");
  assert.equal(wantsResume(audio), true);
  assert.equal(ensureActiveTrack("song1"), true, "the song has to be loaded again");
  assert.match(audio.src, /song1/);
});

test("next up follows the room's own skip order", () => {
  const queue = ["a", "b", "c"].map((id) => ({ id }));
  assert.equal(nextUp({ queue, now_index: 0, now_playing: queue[0] }).id, "b");
  assert.equal(nextUp({ queue, now_index: 1, now_playing: queue[1] }).id, "c");
  assert.equal(nextUp({ queue, now_index: 2, now_playing: queue[2] }).id, "a");
  assert.equal(nextUp({ queue: [queue[0]], now_index: 0, now_playing: queue[0] }), null);
  assert.equal(nextUp({ queue: [], now_index: 0, now_playing: null }), null);
});
