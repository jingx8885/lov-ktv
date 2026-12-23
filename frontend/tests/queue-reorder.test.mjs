import assert from "node:assert/strict";
import { test } from "node:test";
import { dropSlot } from "../public/phone/desk/js/reorder.js";
import { clampKey, keySender } from "../public/shared/ui/js/key.js";

test("a dragged row lands after every row whose middle it has passed", () => {
  const others = [100, 160, 220];
  assert.equal(dropSlot(others, 40), 0);
  assert.equal(dropSlot(others, 159), 1);
  assert.equal(dropSlot(others, 161), 2);
  assert.equal(dropSlot(others, 900), 3);
});

test("keys stay inside the range the room accepts", () => {
  assert.deepEqual([9, -9, 2, "3", null, "x"].map(clampKey), [6, -6, 2, 3, 0, 0]);
});

test("a run of key presses is sent in order and ends on the last one", async () => {
  const sent = [];
  const replies = [];
  const sender = keySender((key) => {
    sent.push(key);
    return new Promise((resolve) => replies.push(() => resolve({ key })));
  });
  const first = sender.choose(1);
  assert.equal(await sender.choose(2), null);
  assert.equal(await sender.choose(3), null);
  assert.deepEqual(sent, [1], "nothing overtakes the press being sent");
  assert.equal(sender.held(), 3);
  replies.shift()();
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual(sent, [1, 3]);
  assert.equal(sender.held(), 3, "an older snapshot still must not win");
  replies.shift()();
  assert.deepEqual(await first, { key: 3 });
  assert.equal(sender.held(), null);
});

test("a failed send lets the room's own key show again", async () => {
  const sender = keySender(() => Promise.reject(new Error("offline")));
  await assert.rejects(sender.choose(2));
  assert.equal(sender.held(), null);
});
