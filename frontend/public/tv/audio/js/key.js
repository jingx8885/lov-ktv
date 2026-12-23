import { $ } from "../../../shared/ui/js/dom.js";
import { setPitch } from "../../../shared/audio/js/pitch/index.js";
import { clampKey, keySender } from "../../../shared/ui/js/key.js";
import { fetchJson } from "../../../shared/ui/js/http.js";
import { api } from "../../api.js";
import { state } from "../../state.js";

let opening = false;
let heldItem = "";

function stageItem() {
  const now = state.room && state.room.now_playing;
  return String((now && now.id) || "");
}

const sender = keySender((key) =>
  // The next song starts in its own key, so a late press is not sent to it.
  stageItem() !== heldItem
    ? Promise.resolve(null)
    : fetchJson("/api/rooms/" + encodeURIComponent(state.room.code) + "/mix", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key_shift: key })
      }).catch(() => null)
);

/** The key the song on stage is sung in, counting a press still being sent. */
export function stageKey() {
  const held = sender.held();
  return held !== null && heldItem === stageItem() ? held : clampKey(state.room && state.room.key_shift);
}

/** Resolves with the room once it has the last of a run of presses. */
export async function chooseKey(key) {
  heldItem = stageItem();
  const hit = await sender.choose(key);
  return hit && hit.data && hit.data.code ? hit.data : null;
}

/**
 * Android TV autoplays without anyone touching the box, so a key change from
 * a phone can be the first thing that needs the audio graph. Routing a media
 * element into a suspended context mutes it, so only do that once the context
 * is known to run; otherwise the song simply stays in its original key.
 */
async function openGraph() {
  const karaoke = $("karaoke");
  if (opening || !window.LovAec || !karaoke || karaoke.paused) return;
  opening = true;
  try {
    await LovAec.ensureCtx();
    const ctx = LovAec.getCtx();
    if (!ctx) return;
    if (ctx.state !== "running") {
      const wait = new Promise((resolve) => {
        setTimeout(resolve, 600);
      });
      await Promise.race([ctx.resume().catch(() => {}), wait]);
    }
    if (ctx.state === "running") api.unlockAudio();
  } finally {
    opening = false;
  }
}

/** Bring the speakers to the key the room asked for. */
export function applyKey() {
  const key = stageKey();
  if (state.audioHook) setPitch(state.audioHook, key);
  else if (key && !state.audioUnlocked) openGraph();
}
