package com.lovktv.tv.feature.host

import com.lovktv.tv.media.MediaRequestHandler
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Contract coverage for the split handler boundaries that do not need a device. */
class HostHandlerContractTest {
    @Test
    fun assetPathsKeepRootAndQueryCompatibility() {
        assertEquals("web/index.html", StaticAssetHandler.assetNameFor("/"))
        assertEquals("web/index.html", StaticAssetHandler.assetNameFor("/?v=abc"))
        assertEquals("web/js/app.js", StaticAssetHandler.assetNameFor("/js/app.js?v=abc"))
    }

    @Test
    fun mediaCachePolicyOnlyCachesSmallMetadataAssets() {
        assertTrue(MediaRequestHandler.shouldCacheName("song.json"))
        assertTrue(MediaRequestHandler.shouldCacheName("cover.jpg"))
        assertFalse(MediaRequestHandler.shouldCacheName("audio.m4a"))
    }

    @Test
    fun routingContractStillClassifiesLanAndProxyPaths() {
        assertEquals(ApiKind.Host, HostGateway.classify("/api/host"))
        assertEquals(ApiKind.Static, HostGateway.classify("/tv.html"))
        assertEquals(ApiKind.Proxy, HostGateway.classify("/api/apps"))
        // The box owns the LAN room, so none of its commands may leak to the cloud.
        assertEquals(ApiKind.RoomRemove("AB12"), HostGateway.classify("/api/rooms/ab12/remove", "POST"))
        assertEquals(ApiKind.RoomMove("AB12"), HostGateway.classify("/api/rooms/ab12/move", "POST"))
        assertEquals(ApiKind.RoomShuffle("AB12"), HostGateway.classify("/api/rooms/ab12/shuffle", "POST"))
        assertEquals(ApiKind.RoomReact("AB12"), HostGateway.classify("/api/rooms/ab12/react", "POST"))
        assertEquals(ApiKind.RoomHistory("AB12"), HostGateway.classify("/api/rooms/ab12/history"))
        assertEquals(ApiKind.Proxy, HostGateway.classify("/api/charts/hot"))
    }
}
