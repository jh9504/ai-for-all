package com.jh9504.subwayalert.core

import org.junit.Assert.assertEquals
import org.junit.Test

class ArrivalResponseTest {
    private val empty = ArrivalResponse.Ok(emptyList())

    @Test
    fun `realtimeArrivalList가 없으면 정보 없음`() =
        assertEquals(empty, ArrivalResponse.parse("""{"errorMessage":{"status":200,"code":"INFO-000"}}"""))

    @Test
    fun `realtimeArrivalList가 비어 있으면 정보 없음`() =
        assertEquals(
            empty,
            ArrivalResponse.parse("""{"errorMessage":{"code":"INFO-000"},"realtimeArrivalList":[]}"""),
        )

    @Test
    fun `빈 본문은 해석 불가`() {
        assertEquals(ArrivalResponse.Unreadable, ArrivalResponse.parse(""))
        assertEquals(ArrivalResponse.Unreadable, ArrivalResponse.parse("  \n"))
        assertEquals(ArrivalResponse.Unreadable, ArrivalResponse.parse("<html>502 Bad Gateway</html>"))
    }

    @Test
    fun `데이터 없음 코드는 오류가 아니다`() =
        assertEquals(empty, ArrivalResponse.parse("""{"status":500,"code":"INFO-200","total":0}"""))

    @Test
    fun `오류 코드를 어느 위치에서든 읽는다`() {
        val expected = ArrivalResponse.ApiError("ERROR-337")
        assertEquals(expected, ArrivalResponse.parse("""{"errorMessage":{"code":"ERROR-337"}}"""))
        assertEquals(expected, ArrivalResponse.parse("""{"status":500,"code":"ERROR-337"}"""))
        assertEquals(expected, ArrivalResponse.parse("<RESULT><CODE>ERROR-337</CODE></RESULT>"))
    }

    @Test
    fun `숫자로 온 필드와 null 필드도 읽는다`() {
        val response = ArrivalResponse.parse(
            """{"errorMessage":{"code":"INFO-000"},"realtimeArrivalList":[
               {"subwayId":1003,"barvlDt":90,"btrainSttus":null}]}"""
        ) as ArrivalResponse.Ok
        val arrival = response.arrivals.single()
        assertEquals("1003", arrival.subwayId)
        assertEquals("90", arrival.barvlDt)
        assertEquals("", arrival.btrainSttus)
    }
}
