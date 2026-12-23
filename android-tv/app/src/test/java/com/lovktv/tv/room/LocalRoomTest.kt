package com.lovktv.tv.room

import com.lovktv.tv.media.CachedSong

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class LocalRoomTest {
    private val songs = listOf(
        CachedSong("s1", "群青", "YOASOBI", "ja", "ready", listOf("karaoke.m4a", "lyrics.json"), true, "rev-s1"),
        CachedSong("s2", "夜に駆ける", "YOASOBI", "ja", "ready", listOf("karaoke.m4a", "lyrics.json"), true),
        CachedSong("busy", "制作中", "x", "zh", "separating", emptyList(), false),
    )

    @Test
    fun enqueueSkipAndPlayCachedSongs() {
        val room = LocalRoom(songLookup = { id -> songs.firstOrNull { it.id == id } })
        val created = room.ensure("OFF1")
        assertEquals("OFF1", created.code)
        room.enqueue("OFF1", "s1")
        var snap = room.enqueue("OFF1", "s2")
        assertEquals(listOf("s1", "s2"), snap.queue.map { it.songId })
        assertEquals("s1", snap.nowPlaying?.songId)
        assertEquals("rev-s1", snap.nowPlaying?.mediaRev)

        snap = room.skip("OFF1")
        assertEquals(listOf("s2"), snap.queue.map { it.songId })
        assertEquals("s2", snap.nowPlaying?.songId)
        assertEquals(0, snap.nowIndex)

        snap = room.enqueue("OFF1", "s1")
        val item = snap.queue.first { it.songId == "s1" }
        snap = room.playNow("OFF1", itemId = item.id)
        assertEquals("s1", snap.nowPlaying?.songId)
    }

    @Test
    fun bumpMovesQueuedSongAfterNowPlaying() {
        val room = LocalRoom(songLookup = { id -> songs.firstOrNull { it.id == id } })
        room.ensure("BUMP1")
        room.enqueue("BUMP1", "s1")
        room.enqueue("BUMP1", "s2")
        var snap = room.enqueue("BUMP1", "busy")
        assertEquals(listOf("s1", "s2", "busy"), snap.queue.map { it.songId })
        val late = snap.queue.first { it.songId == "busy" }
        snap = room.bump("BUMP1", late.id)
        assertEquals("s1", snap.nowPlaying?.songId)
        assertEquals(listOf("s1", "busy", "s2"), snap.queue.map { it.songId })
        snap = room.bump("BUMP1", late.id)
        assertEquals(listOf("s1", "busy", "s2"), snap.queue.map { it.songId })
    }

    @Test
    fun queuesUncachedSongsAndRefreshesWhenReady() {
        val live = songs.associateBy { it.id }.toMutableMap()
        val room = LocalRoom(songLookup = { id -> live[id] })
        room.ensure("OFF2")
        var snap = room.enqueue("OFF2", "busy")
        assertEquals("separating", snap.nowPlaying?.status)
        snap = room.enqueue("OFF2", "missing")
        assertEquals(listOf("busy", "missing"), snap.queue.map { it.songId })
        assertEquals("queued", snap.queue.first { it.songId == "missing" }.status)
        live["missing"] = CachedSong("missing", "新歌", "x", "zh", "ready", listOf("karaoke.m4a"), true, "rev-m")
        room.refreshSong("missing")
        snap = room.snapshot("OFF2")
        val missing = snap.queue.first { it.songId == "missing" }
        assertEquals("ready", missing.status)
        assertEquals("新歌", missing.title)
        assertEquals("rev-m", missing.mediaRev)
    }

    @Test
    fun ensureWithoutCodeReusesSameRoom() {
        val room = LocalRoom(songLookup = { id -> songs.firstOrNull { it.id == id } })
        val first = room.ensure(null)
        val second = room.ensure(null)
        assertEquals(first.code, second.code)
        assertTrue(first.code.matches(Regex("^[A-Z0-9]{4,12}$")))
    }

    @Test
    fun importRemoteSnapshotThenWorkOffline() {
        val room = LocalRoom(songLookup = { id -> songs.firstOrNull { it.id == id } })
        room.importSnapshot(
            """{"code":"EABAB5","vocal_mix":0,"volume":70,"mic_gain":80,"now_index":0,
              "queue":[{"id":"q1","song_id":"s1","position":1,"title":"群青","artist":"YOASOBI","status":"ready","language":"ja"}],
              "now_playing":{"id":"q1","song_id":"s1","position":1,"title":"群青","artist":"YOASOBI","status":"ready","language":"ja"}}""",
        )
        val snap = room.snapshot("EABAB5")
        assertEquals("s1", snap.nowPlaying?.songId)
        assertEquals("rev-s1", snap.nowPlaying?.mediaRev)
        assertEquals(70, snap.volume)
        val skipped = room.skip("EABAB5")
        assertTrue(skipped.queue.isEmpty())
        assertNull(skipped.nowPlaying)
        val paused = room.setMix("EABAB5", paused = true)
        assertTrue(paused.paused)
        assertFalse(room.setMix("EABAB5", paused = false).paused)
    }

    private var clock = 1_000_000L

    private fun filled(code: String): LocalRoom {
        val room = LocalRoom(now = { clock }, songLookup = { id -> songs.firstOrNull { it.id == id } })
        listOf("s1", "s2", "busy").forEach { room.enqueue(code, it) }
        return room
    }

    private fun RoomSnap.ids() = queue.map { it.songId }

    @Test
    fun keyShiftIsClampedAndEndsWithTheSong() {
        val room = filled("KEY1")
        assertEquals(6, room.setMix("KEY1", keyShift = 9).keyShift)
        assertEquals(6, room.setMix("KEY1", volume = 30).keyShift)
        assertEquals(6, room.shuffle("KEY1").keyShift)
        assertEquals(0, room.skip("KEY1").keyShift)
    }

    @Test
    fun queueEditsKeepTheSongOnStage() {
        val room = filled("EDIT1")
        val items = room.snapshot("EDIT1").queue
        assertEquals(listOf("s1", "busy", "s2"), room.move("EDIT1", items[2].id, items[1].id).ids())
        assertEquals(listOf("s1", "s2", "busy"), room.move("EDIT1", items[2].id).ids())
        assertEquals(listOf("s1", "s2", "busy"), room.move("EDIT1", items[0].id).ids())
        room.setMix("EDIT1", paused = true)
        val removed = room.remove("EDIT1", items[1].id)
        assertEquals(listOf("s1", "busy"), removed.ids())
        assertTrue(removed.paused)
        val next = room.remove("EDIT1", items[0].id)
        assertEquals("busy", next.nowPlaying?.songId)
        assertFalse(next.paused)
    }

    @Test
    fun historyKeepsOnlySongsThatHeldTheStage() {
        val room = filled("SUNG1")
        clock += 5_000
        room.skip("SUNG1")
        clock += LocalRoom.SUNG_MIN_MS
        room.skip("SUNG1")
        val songs = org.json.JSONObject(room.historyJson("sung1")).getJSONArray("songs")
        assertEquals(1, songs.length())
        assertEquals("s2", songs.getJSONObject(0).getString("song_id"))
        assertEquals(1, songs.getJSONObject(0).getInt("times"))
    }
}
