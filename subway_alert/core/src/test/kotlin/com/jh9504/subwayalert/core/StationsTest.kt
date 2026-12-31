package com.jh9504.subwayalert.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class StationsTest {
    private val stations = Stations.parse(
        checkNotNull(javaClass.getResource("/stations.json")).readText()
    )

    @Test
    fun 금호() = assertEquals("금호", stations.nearest(37.5482, 127.0160)?.name)

    @Test
    fun 서울() = assertEquals("서울", stations.nearest(37.5546, 126.9706)?.name)

    @Test
    fun `천호는 API 이름이 다르다`() {
        val station = stations.nearest(37.5385, 127.1235)
        assertEquals("천호", station?.name)
        assertEquals("천호(풍납토성)", station?.apiName)
    }

    @Test
    fun `양평은 이름이 같은 두 역을 구분한다`() {
        val yeongdeungpo = checkNotNull(stations.nearest(37.5257, 126.8863))
        assertEquals("양평", yeongdeungpo.name)
        assertEquals(126.8862, yeongdeungpo.lon, 0.0)

        val gyeonggi = checkNotNull(stations.nearest(37.4928, 127.4918))
        assertEquals("양평", gyeonggi.name)
        assertEquals(127.4918, gyeonggi.lon, 0.0)
    }

    @Test
    fun `신촌은 이름이 같은 두 역을 구분한다`() {
        assertEquals(37.5552, checkNotNull(stations.nearest(37.5552, 126.9369)).lat, 0.0)
        assertEquals(37.5597, checkNotNull(stations.nearest(37.5597, 126.9420)).lat, 0.0)
    }

    @Test
    fun `부산에서는 근처에 역이 없다`() = assertNull(stations.nearest(35.1796, 129.0756))

    @Test
    fun `2km를 넘으면 없는 것으로 본다`() {
        val one = Stations(listOf(Station("가", "가", 37.5, 127.0)))
        // 위도 0.01도는 약 1,112m
        assertEquals("가", one.nearest(37.5 + 0.0179, 127.0)?.name) // 약 1,990m
        assertNull(one.nearest(37.5 + 0.0181, 127.0)) // 약 2,013m
    }
}
