"""Key shift, queue editing, sung history and reactions."""

import pytest
from fastapi.testclient import TestClient

from lovktv.domain.room_contract import normalize_key_shift
from lovktv.services import room_runtime
from lovktv.storage import room_store, store


@pytest.fixture
def songs(tmp_path, monkeypatch):
    monkeypatch.setenv("LOVKTV_DATA", str(tmp_path))
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "t.sqlite")
    monkeypatch.setattr(store, "MEDIA_DIR", tmp_path / "media")
    store.init_db()
    out = []
    for name in ("一", "二", "三", "四"):
        song = store.create_song(name, "歌手", "zh")
        store.update_song(song["id"], status="ready")
        out.append(song["id"])
    return out


@pytest.fixture
def clock(monkeypatch):
    now = {"ms": 1_800_000_000_000}
    monkeypatch.setattr(room_store, "now_ms", lambda: now["ms"])
    return now


@pytest.fixture
def client(songs, monkeypatch):
    from lovktv import main

    room_runtime._reactions.clear()
    with TestClient(main.app) as c:
        # Startup may point the store at its own path; the fixture's wins.
        yield c


def fill(code, songs):
    for song_id in songs:
        snap = room_store.enqueue(code, song_id)
    return snap


def order(snap):
    return [item["song_id"] for item in snap["queue"]]


def test_key_shift_is_clamped_and_garbage_is_original_key():
    assert [normalize_key_shift(v) for v in (99, -99, "3", None, "x")] == [6, -6, 3, 0, 0]


def test_key_shift_belongs_to_the_song_on_stage(songs):
    fill("K1", songs[:2])
    assert room_store.set_mix("K1", key_shift=-3)["key_shift"] == -3
    # Queue edits that leave the singer alone keep the key.
    assert room_store.enqueue("K1", songs[2])["key_shift"] == -3
    assert room_store.shuffle("K1")["key_shift"] == -3
    assert room_store.skip("K1")["key_shift"] == 0


def test_move_reorders_and_keeps_the_song_on_stage(songs):
    snap = fill("M1", songs)
    ids = [item["id"] for item in snap["queue"]]
    snap = room_store.move("M1", ids[3], ids[1])
    assert order(snap) == [songs[0], songs[3], songs[1], songs[2]]
    snap = room_store.move("M1", ids[3])
    assert order(snap) == songs
    # The song on stage cannot be dragged away, nor can a vanished target win.
    assert order(room_store.move("M1", ids[0])) == songs
    assert order(room_store.move("M1", ids[2], "gone")) == songs


def test_move_across_the_stage_keeps_now_playing(songs):
    snap = fill("M2", songs)
    ids = [item["id"] for item in snap["queue"]]
    room_store.play_now("M2", item_id=ids[2])
    snap = room_store.move("M2", ids[0])
    assert snap["now_playing"]["id"] == ids[2]
    assert order(snap) == [songs[1], songs[2], songs[3], songs[0]]


def test_shuffle_only_touches_waiting_songs(songs, monkeypatch):
    fill("S1", songs)
    monkeypatch.setattr(room_store.random, "shuffle", lambda items: items.reverse())
    snap = room_store.shuffle("S1")
    assert order(snap) == [songs[0], songs[3], songs[2], songs[1]]
    assert snap["now_playing"]["song_id"] == songs[0]


def test_removing_a_waiting_song_does_not_lift_the_pause(songs):
    snap = fill("R1", songs[:3])
    room_store.set_mix("R1", paused=True)
    snap = room_store.remove_queue_item("R1", snap["queue"][1]["id"])
    assert order(snap) == [songs[0], songs[2]]
    assert int(snap["paused"]) == 1
    snap = room_store.remove_queue_item("R1", snap["queue"][0]["id"])
    assert snap["now_playing"]["song_id"] == songs[2]
    assert int(snap["paused"]) == 0


def test_history_records_only_songs_that_held_the_stage(songs, clock):
    fill("H1", songs[:3])
    clock["ms"] += 5_000
    room_store.skip("H1")
    clock["ms"] += room_store.SUNG_MIN_MS
    room_store.skip("H1")
    assert [row["song_id"] for row in room_store.room_history("H1")] == [songs[1]]


def test_history_counts_repeats_and_feeds_the_hot_chart(songs, clock):
    for code, picks in (("H2", [songs[0], songs[0], songs[1]]), ("H3", [songs[0]])):
        for song_id in picks:
            room_store.enqueue(code, song_id)
            clock["ms"] += 90_000
            room_store.skip(code)
    rows = room_store.room_history("H2")
    assert [(row["song_id"], row["times"]) for row in rows] == [(songs[1], 1), (songs[0], 2)]
    hot = room_store.hot_songs()
    assert [(row["song_id"], row["times"]) for row in hot] == [(songs[0], 3), (songs[1], 1)]
    assert "room" not in hot[0]
    clock["ms"] += 31 * 86_400_000
    assert room_store.hot_songs() == []


def test_history_follows_deleted_songs_and_rooms(songs, clock):
    for song_id in songs[:2]:
        room_store.enqueue("H4", song_id)
        clock["ms"] += 90_000
        room_store.skip("H4")
    store.delete_song(songs[0])
    assert [row["song_id"] for row in room_store.room_history("H4")] == [songs[1]]
    room_store.delete_room("H4")
    assert room_store.room_history("H4") == []


def test_snapshot_hides_stage_bookkeeping(songs):
    snap = fill("B1", songs[:1])
    assert not any(key.startswith("stage_") for key in snap)


def test_http_queue_tools_broadcast_to_the_tv(client, songs):
    for song_id in songs[:3]:
        client.post("/api/rooms/WEB1/queue", json={"song_id": song_id})
    with client.websocket_connect("/ws/rooms/WEB1") as tv:
        ids = [item["id"] for item in tv.receive_json()["room"]["queue"]]
        moved = client.post("/api/rooms/WEB1/move", json={"id": ids[2], "before": ids[1]})
        assert order(moved.json()) == [songs[0], songs[2], songs[1]]
        assert order(tv.receive_json()["room"]) == [songs[0], songs[2], songs[1]]
        client.post("/api/rooms/WEB1/mix", json={"key_shift": 9})
        assert tv.receive_json()["room"]["key_shift"] == 6
        client.post("/api/rooms/WEB1/remove", json={"id": ids[2]})
        assert order(tv.receive_json()["room"]) == [songs[0], songs[1]]
        tv.send_json({"action": "shuffle"})
        assert tv.receive_json()["type"] == "snapshot"


def test_reactions_reach_the_tv_and_are_rate_limited(client):
    with client.websocket_connect("/ws/rooms/FUN1") as tv:
        tv.receive_json()
        assert client.post("/api/rooms/FUN1/react", json={"kind": "clap"}).json() == {"ok": True}
        assert tv.receive_json() == {"type": "reaction", "kind": "clap"}
        hits = [
            client.post("/api/rooms/FUN1/react", json={"kind": "heart"}).json()["ok"]
            for _ in range(room_runtime.REACTION_BURST)
        ]
        assert hits[-1] is False
    assert client.post("/api/rooms/FUN1/react", json={"kind": "<b>"}).status_code == 400


def test_reaction_window_reopens():
    room_runtime._reactions.clear()
    assert all(room_runtime.allow_reaction("k", 1.0) for _ in range(room_runtime.REACTION_BURST))
    assert not room_runtime.allow_reaction("k", 1.5)
    assert room_runtime.allow_reaction("k", 1.0 + room_runtime.REACTION_WINDOW_S)


def test_history_and_chart_endpoints(client, songs, clock):
    room_store.enqueue("API1", songs[0])
    clock["ms"] += 90_000
    room_store.skip("API1")
    assert client.get("/api/rooms/api1/history").json()["songs"][0]["song_id"] == songs[0]
    assert client.get("/api/charts/hot").json()["songs"][0]["times"] == 1
