package com.jh9504.subwayalert.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.net.URI

class ArrivalRequestTest {
    @Test
    fun `괄호와 쉼표와 빈칸이 있는 이름도 그대로 전달된다`() {
        for (name in listOf("금호", "4.19민주묘지", "천호(풍납토성)", "남한산성입구(성남법원, 검찰청)")) {
            val url = ArrivalRequest.url("KEY", name)
            assertTrue(url, url.all { it.code in 33..126 } && '+' !in url)
            assertEquals("/api/subway/KEY/json/realtimeStationArrival/0/30/$name", URI(url).path)
        }
    }

    @Test
    fun `잘못 입력한 키가 주소를 바꾸지 못한다`() =
        assertEquals(
            "http://swopenapi.seoul.go.kr/api/subway/a%2F..%3Fb/json/realtimeStationArrival/0/30/A",
            ArrivalRequest.url("a/..?b", "A"),
        )
}
