import { $, escapeHtml } from "../../../shared/ui/js/dom.js";
import { keyLabel } from "../../../shared/ui/js/key.js";
import { songArtist, songTitle } from "../../../shared/ui/js/song.js";
import { t } from "../../../shared/i18n/js/i18n.js";
import { state } from "../../state.js";
import { stageKey } from "../../audio/js/key.js";
import { nextUp } from "../../playback/js/runtime/state.js";

const REACTIONS = { clap: "👏", heart: "❤️", fire: "🔥", laugh: "😆", rose: "🌹" };
const MAX_FLOATING = 24;
/** Long enough to find the mic, short enough to stay out of the last chorus. */
const NEXT_UP_S = 20;

let toastTimer = 0;
let lastKey = { item: "", key: 0 };
let shownNext = "";

function showHud(text) {
  const el = $("tvHud");
  if (!el) return;
  el.textContent = text;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    el.hidden = true;
  }, 1800);
}

/** Announce a key change, but not the reset that comes with the next song. */
export function paintKeyHud(room) {
  const now = room && room.now_playing;
  const item = String((now && now.id) || "");
  const key = stageKey();
  const changed = item && item === lastKey.item && key !== lastKey.key;
  lastKey = { item, key };
  if (changed) showHud(`${t("common.key")} ${keyLabel(key)}`);
}

export function paintNextUp() {
  const el = $("nextUp");
  const karaoke = $("karaoke");
  if (!el || !karaoke) return;
  const left = karaoke.duration - karaoke.currentTime;
  const song = left > 0 && left <= NEXT_UP_S && !karaoke.paused ? nextUp(state.room) : null;
  const id = song ? String(song.id) : "";
  if (id === shownNext) return;
  shownNext = id;
  el.hidden = !song;
  if (!song) return;
  const artist = songArtist(song);
  el.innerHTML =
    `<span>${escapeHtml(t("tv.nextUp"))}</span><b>${escapeHtml(songTitle(song))}</b>` +
    (artist ? `<em>${escapeHtml(artist)}</em>` : "");
}

export function floatReaction(kind) {
  const layer = $("reactions");
  const glyph = Object.prototype.hasOwnProperty.call(REACTIONS, kind) ? REACTIONS[kind] : "";
  if (!layer || !glyph) return;
  while (layer.childElementCount >= MAX_FLOATING) layer.firstElementChild.remove();
  const el = document.createElement("span");
  el.textContent = glyph;
  el.style.right = `${4 + Math.random() * 16}%`;
  el.style.fontSize = `${44 + Math.random() * 28}px`;
  el.style.setProperty("--sway", `${Math.round(Math.random() * 120 - 60)}px`);
  el.addEventListener("animationend", () => el.remove());
  layer.appendChild(el);
}

export function bindHud() {
  const karaoke = $("karaoke");
  if (!karaoke) return () => {};
  const events = ["timeupdate", "pause", "emptied"];
  events.forEach((name) => karaoke.addEventListener(name, paintNextUp));
  return () => {
    clearTimeout(toastTimer);
    events.forEach((name) => karaoke.removeEventListener(name, paintNextUp));
  };
}
