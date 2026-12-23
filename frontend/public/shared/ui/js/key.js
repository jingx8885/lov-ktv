import { t } from "../../i18n/js/i18n.js";

/** Matches KEY_SHIFT_MAX in the backend room contract. */
export const KEY_MAX = 6;

export function clampKey(value) {
  const n = Math.trunc(Number(value)) || 0;
  return Math.max(-KEY_MAX, Math.min(KEY_MAX, n));
}

/** "Original", "+2", "−3" */
export function keyLabel(value) {
  const n = clampKey(value);
  if (!n) return t("common.keyOriginal");
  return n > 0 ? `+${n}` : `−${-n}`;
}

/**
 * Send key presses one at a time, newest last. Until the room has confirmed
 * the last one, `held()` is what the singer chose: a snapshot written before
 * the press can still arrive after it, and must not undo it.
 * @param {(key: number) => Promise<any>} post
 */
export function keySender(post) {
  /** @type {number | null} */
  let held = null;
  let sending = false;
  return {
    held: () => held,
    /** Resolves with the last reply, or null when an earlier call is sending. */
    async choose(key) {
      held = clampKey(key);
      if (sending) return null;
      sending = true;
      try {
        let sent;
        let reply;
        do {
          sent = held;
          reply = await post(sent);
        } while (held !== sent);
        return reply || null;
      } finally {
        sending = false;
        held = null;
      }
    }
  };
}
