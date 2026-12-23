import { $ } from "../../../shared/ui/js/dom.js";

let dragging = false;

/** The desk repaints every poll; a row must not vanish from under a finger. */
export function reordering() {
  return dragging;
}

/**
 * Where a dragged row lands: the number of other rows whose middle is above it.
 * @param {number[]} middles vertical centres of the other rows, top to bottom
 * @param {number} y centre of the dragged row
 */
export function dropSlot(middles, y) {
  return middles.filter((middle) => middle < y).length;
}

/**
 * Let waiting songs be dragged by their grip, or stepped with the arrow keys.
 * @param {(id: string, before: string) => void} onMove `before` is "" for last
 */
export function bindReorder(onMove) {
  const list = $("queue");
  if (!list || list.dataset.reorder) return;
  list.dataset.reorder = "1";

  const waiting = () => [...list.querySelectorAll("[data-waiting]")];

  list.addEventListener("pointerdown", (event) => {
    const grip = event.target.closest("[data-grip]");
    if (!grip || dragging || (event.button && event.button !== 0)) return;
    event.preventDefault();
    const row = grip.closest("[data-waiting]");
    const rows = waiting();
    const from = rows.indexOf(row);
    const others = rows.filter((item) => item !== row);
    const startScroll = list.scrollTop;
    const box = row.getBoundingClientRect();
    const middles = others.map((item) => {
      const rect = item.getBoundingClientRect();
      return rect.top + rect.height / 2;
    });
    const middle = box.top + box.height / 2;
    let slot = from;
    let pointerY = event.clientY;
    let frame = 0;
    dragging = true;
    row.classList.add("is-dragging");
    grip.setPointerCapture(event.pointerId);

    const travel = () => pointerY - event.clientY + (list.scrollTop - startScroll);
    const paint = () => {
      const bounds = list.getBoundingClientRect();
      const edge = 48;
      // Scroll while holding near an edge, or long queues cannot be crossed.
      if (pointerY < bounds.top + edge) list.scrollTop -= 8;
      else if (pointerY > bounds.bottom - edge) list.scrollTop += 8;
      const dy = travel();
      row.style.transform = `translateY(${dy}px)`;
      slot = dropSlot(middles, middle + dy);
      others.forEach((item, i) => {
        const shift = i >= from && i < slot ? -box.height : i < from && i >= slot ? box.height : 0;
        item.style.transform = shift ? `translateY(${shift}px)` : "";
      });
      frame = requestAnimationFrame(paint);
    };
    const move = (next) => {
      pointerY = next.clientY;
    };
    const finish = (done) => {
      cancelAnimationFrame(frame);
      grip.removeEventListener("pointermove", move);
      grip.removeEventListener("pointerup", done);
      grip.removeEventListener("pointercancel", cancel);
      row.classList.remove("is-dragging");
      rows.forEach((item) => {
        item.style.transform = "";
      });
      dragging = false;
    };
    const drop = (last) => {
      // A quick flick can lift before the frame that would have painted it.
      pointerY = last.clientY;
      slot = dropSlot(middles, middle + travel());
      finish(drop);
      if (slot === from) return;
      const before = others[slot] || null;
      // Show the result now; the server's order repaints over it.
      if (before) before.before(row);
      else others[others.length - 1].after(row);
      onMove(row.dataset.waiting, before ? before.dataset.waiting : "");
    };
    const cancel = () => finish(drop);
    grip.addEventListener("pointermove", move);
    grip.addEventListener("pointerup", drop);
    grip.addEventListener("pointercancel", cancel);
    frame = requestAnimationFrame(paint);
  });

  list.addEventListener("keydown", (event) => {
    const grip = event.target.closest("[data-grip]");
    const step = event.key === "ArrowUp" ? -1 : event.key === "ArrowDown" ? 1 : 0;
    if (!grip || !step) return;
    event.preventDefault();
    const rows = waiting();
    const at = rows.indexOf(grip.closest("[data-waiting]"));
    const to = at + step;
    if (to < 0 || to >= rows.length) return;
    const before = step < 0 ? rows[to] : rows[to + 1];
    onMove(rows[at].dataset.waiting, before ? before.dataset.waiting : "");
  });
}
