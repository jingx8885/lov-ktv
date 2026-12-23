import { $ } from "../../../shared/ui/js/dom.js";
import { t } from "../../../shared/i18n/js/i18n.js";
import { tvBound } from "../../origin.js";
import { hasNativeScan as nativePhone } from "../../platform.js";

export const WHO_ICO =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 12a4 4 0 100-8 4 4 0 000 8zm0 1.8c-4.2 0-7.6 2.1-7.6 4.7V20h15.2v-1.5c0-2.6-3.4-4.7-7.6-4.7z"/></svg>';
export const ROOM_ICO =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10.8L12 4l8 6.8V20a1 1 0 01-1 1h-5.2v-6.2H10.2V21H5a1 1 0 01-1-1v-9.2z"/></svg>';
export const ICO = {
  note: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4v11.2A3.4 3.4 0 1012.4 12H11V8h6V4H9z"/></svg>',
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6.2v11.6L18.8 12z"/></svg>',
  bump: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5l6.5 6.5-1.4 1.4L12 7.8 6.9 12.9 5.5 11.5 12 5zm0 6.2l6.5 6.5-1.4 1.4L12 14l-5.1 5.1-1.4-1.4L12 11.2z"/></svg>',
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5h5v14H5zm9 0h5v14h-5z"/></svg>',
  loading:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4a8 8 0 108 8" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/></svg>',
  listen:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12a7 7 0 0114 0v6a2 2 0 01-2 2h-2v-7h3a6 6 0 00-12 0h3v7H7a2 2 0 01-2-2v-6z"/></svg>',
  plus: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z"/></svg>',
  check:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.2 16.4L5 12.2l1.4-1.4 2.8 2.8L17.5 5 19 6.4z"/></svg>',
  star: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5l2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3.5z"/></svg>',
  plAdd:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h9v2H4zm0 4h9v2H4zm0 4h6v2H4zm12-8v5.6a3.4 3.4 0 102 3.1V6h3V4h-5z"/></svg>',
  refresh:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5a7 7 0 105.7 2.9l-1.6 1.2A5 5 0 1112 7h-2.2L13 3.8 16.2 7H14a7 7 0 00-2-2z"/></svg>',
  trash:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6l1 2h5v2H3V5h5l1-2zm1 6h2v9h-2V9zm4 0h2v9h-2V9zM8 9h2v9H8V9z"/></svg>',
  save: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l4 4v14H5V3zm2 2v6h10V5H7zm10 16v-7H7v7h10zM9 6h6v3H9V6z"/></svg>',
  edit: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16v2H4zm0 5h10v2H4zm0 5h16v2H4zm13.2-8.8l1.6 1.6-2.3 2.3 1.2 1.2 2.3-2.3 1.6 1.6V6h-4.4z"/></svg>',
  grip: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 8h14v2H5zm0 6h14v2H5z"/></svg>',
  close:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 10.6L6.7 5.3 5.3 6.7 10.6 12l-5.3 5.3 1.4 1.4L12 13.4l5.3 5.3 1.4-1.4L13.4 12l5.3-5.3-1.4-1.4z"/></svg>',
  more: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg>',
  seq: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h10v2H4zm0 5h10v2H4zm0 5h7v2H4zm12.2-1.2L19 18l3.8-3.2-1.2-1.5-1.6 1.3V7h-2v7.6l-1.6-1.3z"/></svg>',
  shuffle:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17 3h4v4h-2V6.4l-3.2 3.2-1.4-1.4L17.6 5H17V3zM3 7h6.6l7 7H21v2h-5.6l-7-7H3V7zm14 8.6l3.2 3.2V17h2v4h-4v-2h1.6L14.6 15l1.4-1.4 1 1zM3 15h4.6l2.2-2.2 1.4 1.4L8.4 17H3v-2z"/></svg>',
  learn:
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.2A2.2 2.2 0 016.2 3H20v16.2H6.6A2.6 2.6 0 014 16.6V5.2zM6.2 5H18v12.2H6.6a.6.6 0 01-.6-.6V5.2c0-.1.1-.2.2-.2zM8 7.2h8V9H8V7.2zm0 3.6h8v1.8H8v-1.8z"/></svg>'
};

export function songLetter(text) {
  const folded = String(text || "").normalize("NFKC");
  for (const ch of folded) {
    if (/[A-Za-z]/.test(ch)) return ch.toUpperCase();
    if (/[0-9]/.test(ch)) return "#";
  }
  return "#";
}

export function paintTopRoom(code) {
  const unbound = nativePhone() && !tvBound();
  const fallback = unbound ? t("phone.top.unbound") : t("phone.top.room");
  const text = unbound
    ? fallback
    : String(code || $("room").value || fallback)
        .trim()
        .slice(0, 8) || fallback;
  $("topRoom").innerHTML = `${ROOM_ICO}<span>${text}</span>`;
}

export function paintTopWho(user) {
  if (user && user.avatar) {
    $("topWho").innerHTML = `<img alt="" src="${user.avatar}">`;
    return;
  }
  const mark = user ? String(user.username || user.sid || user.nickname || "").slice(0, 1) : "";
  $("topWho").innerHTML = mark ? `<em>${mark}</em>` : WHO_ICO;
}
