import { $ } from "../../../shared/ui/js/dom.js";
import { fetchJson } from "../../../shared/ui/js/http.js";
import { clampKey, KEY_MAX, keyLabel, keySender } from "../../../shared/ui/js/key.js";
import { t } from "../../../shared/i18n/js/i18n.js";
import { roomUrl } from "../../origin.js";
import { api } from "../../api.js";
import { showToast } from "../../ui/js/toast.js";
import { postMix } from "../../room/js/room/mix.js";

let key = 0;
let roomKey = 0;
let saveTimer = 0;
const sender = keySender((value) => Promise.resolve(postMix({ key_shift: value })));

export function paintKey(value) {
  roomKey = clampKey(value);
  // A press not yet confirmed must not be undone by an older room snapshot.
  if (saveTimer || sender.held() !== null) return;
  showKey(value);
}

function showKey(value) {
  key = clampKey(value);
  $("keyVal").textContent = keyLabel(key);
  $("keyVal").classList.toggle("on", key !== 0);
  $("keyDown").disabled = key <= -KEY_MAX;
  $("keyUp").disabled = key >= KEY_MAX;
}

function chooseKey(value) {
  if (api.needTvOrRoom && api.needTvOrRoom()) return;
  showKey(value);
  clearTimeout(saveTimer);
  saveTimer = window.setTimeout(async () => {
    saveTimer = 0;
    await sender.choose(key);
    paintKey(roomKey);
  }, 160);
}

async function react(btn) {
  if (api.needTvOrRoom && api.needTvOrRoom()) return;
  btn.classList.remove("is-sent");
  void btn.offsetWidth;
  btn.classList.add("is-sent");
  const code = $("room").value.trim().toUpperCase();
  const hit = await fetchJson(roomUrl(`/api/rooms/${encodeURIComponent(code)}/react`), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ kind: btn.dataset.react })
  }).catch(() => null);
  if (!hit || !hit.ok) showToast(t("phone.react.fail"));
}

export function bindParty() {
  $("keyDown").onclick = () => chooseKey(key - 1);
  $("keyUp").onclick = () => chooseKey(key + 1);
  $("keyVal").onclick = () => chooseKey(0);
  document.querySelectorAll("[data-react]").forEach((btn) => {
    btn.onclick = () => react(btn);
  });
}
