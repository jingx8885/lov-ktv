import { $, escapeHtml } from "../../../shared/ui/js/dom.js";
import { fetchJson } from "../../../shared/ui/js/http.js";
import { t } from "../../../shared/i18n/js/i18n.js";
import { songArt } from "../../../shared/ui/js/art.js";
import { songArtist, songTitle } from "../../../shared/ui/js/song.js";
import { roomUrl } from "../../origin.js";
import { ICO } from "../../ui/js/icons.js";
import { paintQueuedSongs, queueSong } from "./library.js";

let scope = "room";
let loadId = 0;

function row(song) {
  const id = escapeHtml(song.song_id);
  const meta = [songArtist(song), t("phone.sung.times", { n: song.times })].filter(Boolean).map(escapeHtml).join(" · ");
  const add =
    song.status === "ready"
      ? `<button class="row-action queue-action" type="button" data-queue="${id}" aria-label="${t("phone.desk.add")}">${ICO.plus}<span>${t("phone.desk.add")}</span></button>`
      : "";
  return `
    <div class="desk-row">
      ${songArt(song)}
      <div class="desk-copy"><b>${escapeHtml(songTitle(song))}</b><span class="tiny">${meta}</span></div>
      <div class="desk-actions">${add}</div>
    </div>`;
}

function empty(text) {
  return `<div class="empty-state"><span class="empty-ico" aria-hidden="true"></span><p>${escapeHtml(text)}</p></div>`;
}

export async function loadSung() {
  const list = $("sungList");
  if (!list) return;
  const id = (loadId += 1);
  const code = $("room").value.trim().toUpperCase();
  document.querySelectorAll("[data-sung]").forEach((btn) => {
    btn.classList.toggle("on", btn.dataset.sung === scope);
  });
  if (scope === "room" && !code) {
    list.innerHTML = empty(t("phone.desk.needRoom"));
    return;
  }
  const url = scope === "hot" ? "/api/charts/hot" : roomUrl(`/api/rooms/${encodeURIComponent(code)}/history`);
  const hit = await fetchJson(url).catch(() => null);
  if (id !== loadId) return;
  const songs = hit && hit.ok && hit.data && hit.data.songs;
  if (!songs) list.innerHTML = empty(t("phone.sung.fail"));
  else
    list.innerHTML = songs.map(row).join("") || empty(t(scope === "hot" ? "phone.sung.emptyHot" : "phone.sung.empty"));
  list.querySelectorAll("[data-queue]").forEach((btn) => {
    btn.onclick = () => queueSong(btn.dataset.queue, btn);
  });
  paintQueuedSongs();
}

export function bindSung() {
  document.querySelectorAll("[data-sung]").forEach((btn) => {
    btn.onclick = () => {
      scope = btn.dataset.sung === "hot" ? "hot" : "room";
      loadSung();
    };
  });
}
