import { $, escapeHtml } from "../../../shared/ui/js/dom.js";
import { fetchJson } from "../../../shared/ui/js/http.js";
import { adoptLan, lanOrigin, noWifi, roomUrl } from "../../origin.js";
import { t } from "../../../shared/i18n/js/i18n.js";
import { STATUS } from "../../../shared/ui/js/status.js";
import { api } from "../../api.js";
import { ICO, paintTopRoom } from "../../ui/js/icons.js";
import { showToast } from "../../ui/js/toast.js";
import { showActionSheet } from "../../ui/js/overlays.js";
import { paintQueuedSongs, showDeskPane } from "./library.js";
import { bindReorder, reordering } from "./reorder.js";
import { songArtist, songTitle } from "../../../shared/ui/js/song.js";
import { songArt } from "../../../shared/ui/js/art.js";
import { fetchRoom, roomStamp } from "../../room/js/room/state.js";

let lastLanFailAt = 0;
let lastRoomStamp = "";

/** Send one queue edit and repaint from the room it returns. */
async function editQueue(action, body, done) {
  const code = $("room").value.trim();
  const { ok, data } = await fetchJson(roomUrl(`/api/rooms/${code}/${action}`), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {})
  }).catch(() => ({ ok: false, data: {} }));
  if (!ok || !data.code) showToast(data.detail || t("phone.desk.editFailed"));
  else if (done) showToast(done);
  await loadRoom(ok && data.code ? { room: data } : undefined);
}

export function bindQueueTools() {
  $("queueShuffle").onclick = () => editQueue("shuffle", null, t("phone.desk.shuffled"));
  bindReorder((id, before) => editQueue("move", { id, before }));
}

/** Repainting replaces the grip that arrow keys are being pressed on. */
function keepGripFocus() {
  const grip = document.activeElement && document.activeElement.closest("#queue [data-grip]");
  const row = /** @type {HTMLElement | null} */ (grip && grip.closest("[data-waiting]"));
  const id = row && row.dataset.waiting;
  return () => {
    if (!id) return;
    const next = $("queue").querySelector(`[data-waiting="${CSS.escape(id)}"] [data-grip]`);
    if (next) /** @type {HTMLElement} */ (next).focus({ preventScroll: true });
  };
}

async function removeFromQueue(btn) {
  const go = await showActionSheet({
    title: t("phone.desk.removeTitle"),
    message: btn.dataset.title,
    confirm: t("phone.desk.remove"),
    danger: true
  });
  if (go) editQueue("remove", { id: btn.dataset.remove }, t("phone.desk.removed"));
}

export async function loadRoom(opts) {
  const quiet = !!(opts && opts.quiet);
  const injected = opts && opts.room;
  const code = $("room").value.trim();
  if (!code) {
    if ($("nowBar")) $("nowBar").classList.add("is-idle");
    if ($("nowCard") && !$("nowCard").innerHTML.trim()) {
      $("nowCard").innerHTML =
        `<div class="now-idle"><span class="now-cover">${ICO.listen}</span><div><b>${t("phone.desk.idle")}</b><p class="tiny">${t("phone.desk.idleHint")}</p></div></div>`;
    }
    return;
  }
  let ok = true;
  /** @type {Room | null} */
  let room = injected && injected.code ? injected : null;
  if (!room) {
    ({ ok, data: room } = await fetchRoom(code));
    if ((!ok || !room.code) && lanOrigin()) {
      for (let i = 0; i < 3 && (!ok || !room.code); i++) {
        await new Promise((resolve) => {
          setTimeout(resolve, 200);
        });
        ({ ok, data: room } = await fetchRoom(code));
      }
    }
  } else {
    ok = true;
  }
  if (!ok || !room || !room.code) {
    if (lanOrigin() && !noWifi()) {
      const cloud = await fetchJson("/api/rooms/" + code).catch(() => ({ ok: false, data: {} }));
      if (cloud.ok && cloud.data && cloud.data.code && adoptLan(cloud.data)) return;
    }
    if (!quiet && lanOrigin() && Date.now() - lastLanFailAt > 8000) {
      lastLanFailAt = Date.now();
      showToast(t("phone.room.lanFail"));
    }
    return;
  }
  if (adoptLan(room)) return;
  if (reordering()) return;
  paintQueuedSongs(room);
  const stamp = roomStamp(room);
  if (quiet && stamp === lastRoomStamp && $("queue").querySelector(".desk-row, .empty-state")) return;
  lastRoomStamp = stamp;
  $("roomState").textContent = t("phone.room.stat", { code: room.code, n: room.queue.length });
  paintTopRoom(room.code);
  const now = room.now_playing;
  const mix = room.vocal_mix || 0;
  api.paintVocalMix(mix);
  api.paintMix(room);
  api.connectRoomRtc(code);
  if ($("queueCount")) $("queueCount").textContent = room.queue.length ? String(room.queue.length) : "";
  if ($("nowBar")) $("nowBar").classList.toggle("is-idle", !now);
  $("nowCard").innerHTML = now
    ? `<div class="now-hit">
            ${songArt(now, { cls: "art-now", playing: now.status === "ready" })}
            <div>
              <p class="kicker">${now.status === "ready" ? t("phone.desk.now") : STATUS[now.status] || now.status}</p>
              <b>${escapeHtml(songTitle(now))}</b>
              <p class="tiny">${escapeHtml(songArtist(now))}</p>
            </div>
          </div>`
    : `<div class="now-idle">
            <span class="now-cover">${ICO.listen}</span>
            <div><b>${t("phone.desk.idle")}</b><p class="tiny">${t("phone.desk.idleHint")}</p></div>
          </div>`;
  const waiting = room.queue.length - (now ? (room.now_index || 0) + 1 : 0);
  $("queueTools").hidden = waiting < 2;
  $("queueWaiting").textContent = t("phone.desk.waiting", { n: waiting });
  const refocus = keepGripFocus();
  $("queue").innerHTML =
    room.queue
      .map((item, i) => {
        const playing = i === room.now_index;
        const ready = item.status === "ready";
        const canBump = !playing && i > (room.now_index || 0) + 1;
        const isWaiting = i > (room.now_index || 0);
        const grip =
          isWaiting && waiting > 1
            ? `<button class="queue-grip" type="button" data-grip aria-label="${t("phone.desk.drag")}">${ICO.grip}</button>`
            : "";
        return `
        <div class="desk-row ${playing ? "on" : ""}" ${isWaiting ? `data-waiting="${item.id}"` : ""}>
          ${grip}
          ${songArt(item, { playing })}
          <div class="desk-copy">
            <b>${escapeHtml(songTitle(item))}</b>
            <span class="tiny">${
              [songArtist(item), playing ? t("phone.desk.now") : ready ? "" : STATUS[item.status] || item.status]
                .filter(Boolean)
                .map(escapeHtml)
                .join(" · ") || t("phone.desk.nextQueued")
            }</span>
          </div>
          <div class="desk-actions">
            <button class="row-action queue-action ${playing ? "on" : ""}" data-play="${item.id}" aria-label="${t("phone.desk.playThis")}">${ICO.play}<span>${t("phone.desk.playThis")}</span></button>
            ${canBump ? `<button class="row-action ghost" data-bump="${item.id}" aria-label="${t("phone.desk.bump")}">${ICO.bump}</button>` : ""}
            ${playing ? "" : `<button class="row-action ghost" data-remove="${item.id}" data-title="${escapeHtml(songTitle(item)).replace(/"/g, "&quot;")}" aria-label="${t("phone.desk.remove")}">${ICO.close}</button>`}
          </div>
        </div>`;
      })
      .join("") ||
    `<div class="empty-state"><span class="empty-ico" aria-hidden="true"></span><p>${t("phone.desk.emptyQueue")}</p><button class="btn primary" type="button" data-go-lib>${t("phone.desk.goLib")}</button></div>`;
  $("queue")
    .querySelectorAll("[data-play]")
    .forEach((btn) => {
      btn.onclick = async () => {
        const { ok, data } = await fetchJson(roomUrl(`/api/rooms/${code}/play`), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: btn.dataset.play })
        });
        if (!ok) showToast(data.detail || t("phone.desk.cantQueue"));
        loadRoom({ room: data });
      };
    });
  $("queue")
    .querySelectorAll("[data-bump]")
    .forEach((btn) => {
      btn.onclick = async () => {
        const { ok, data } = await fetchJson(roomUrl(`/api/rooms/${code}/bump`), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: btn.dataset.bump })
        });
        if (!ok) showToast(data.detail || t("phone.desk.cantQueue"));
        else showToast(t("phone.desk.bumped"));
        loadRoom({ room: data });
      };
    });
  $("queue")
    .querySelectorAll("[data-remove]")
    .forEach((btn) => {
      btn.onclick = () => removeFromQueue(btn);
    });
  refocus();
  const goLib = $("queue").querySelector("[data-go-lib]");
  if (goLib) goLib.onclick = () => showDeskPane("lib");
}
