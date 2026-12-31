package com.jh9504.subwayalert.core

import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.Instant
import java.time.OffsetDateTime

class ArrivalTextTest {

    @Test
    fun `방면 2개 - 명세 9장의 실제 응답`() {
        val body = """
            {"errorMessage":{"status":200,"code":"INFO-000"},"realtimeArrivalList":[
            {"subwayId":"1003","updnLine":"상행","trainLineNm":"대화행 - 약수방면","barvlDt":"90","bstatnNm":"대화","arvlMsg2":"전역 도착","arvlCd":"5","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"},
            {"subwayId":"1003","updnLine":"상행","trainLineNm":"대화행 - 약수방면","barvlDt":"390","bstatnNm":"대화","arvlMsg2":"6분 30초 후 (신사)","arvlCd":"99","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"},
            {"subwayId":"1003","updnLine":"하행","trainLineNm":"오금행 - 옥수방면","barvlDt":"90","bstatnNm":"오금","arvlMsg2":"전역 도착","arvlCd":"5","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"},
            {"subwayId":"1003","updnLine":"하행","trainLineNm":"오금행 - 옥수방면","barvlDt":"300","bstatnNm":"오금","arvlMsg2":"5분 후 (충무로)","arvlCd":"99","btrainSttus":"일반","recptnDt":"2026-12-30 09:47:25"}
            ]}
        """
        val arrivals = (ArrivalResponse.parse(body) as ArrivalResponse.Ok).arrivals

        assertEquals(
            """
            📍 금호역
            🟠 3호선 약수 방면
            09:48 · 곧 도착 (대화행)
            09:53 · 5분 남음 (대화행)
            🟠 3호선 옥수 방면
            09:48 · 곧 도착 (오금행)
            09:52 · 4분 남음 (오금행)
            """.trimIndent(),
            ArrivalText.format("금호", arrivals, at("2026-12-30T09:48:00")),
        )
    }

    /** 명세 7장 두 번째 예시. 원본 응답이 없어 예시 결과가 나오도록 입력을 구성했다. */
    @Test
    fun `방면 4개 - 명세 7장의 시청역 예시`() {
        val now = at("2026-12-31T11:08:20")
        val arrivals = listOf(
            // 2호선이 먼저 와도 호선 코드 순으로 정렬된다.
            arrival("1002", "성수행 - 충정로방면", "성수", sec = 240, made = "2026-12-31 11:08:00"),
            arrival("1002", "성수행 - 충정로방면", "성수", sec = 540, made = "2026-12-31 11:08:00"),
            arrival("1002", "성수행 - 을지로입구방면", "성수", sec = 90, made = "2026-12-31 11:08:00"),
            arrival("1002", "성수행 - 을지로입구방면", "성수", sec = 390, made = "2026-12-31 11:08:00"),
            arrival("1001", "양주행 - 종각방면", "양주", code = "1", made = "2026-12-31 11:07:40"),
            arrival("1001", "동두천행 - 종각방면", "동두천", msg = "[8]번째 전역 (개봉)", made = "2026-12-31 11:07:40"),
            arrival("1001", "용산행 - 서울방면", "용산", code = "0", made = "2026-12-31 11:07:40"),
        )
        assertEquals(
            """
            📍 시청역
            🔵 1호선 종각 방면
            양주행 지금 도착 · 동두천행 8역 전
            🔵 1호선 서울 방면
            용산행 지금 도착
            🟢 2호선 충정로 방면
            11:12 성수행 3분 · 11:17 성수행 8분
            🟢 2호선 을지로입구 방면
            11:09 성수행 1분 · 11:14 성수행 6분
            """.trimIndent(),
            ArrivalText.format("시청", arrivals, now),
        )
    }

    @Test
    fun `방면 5개 이상은 한 줄에 하나씩`() {
        val arrivals = listOf("가", "나", "다", "라", "마").flatMap {
            listOf(
                arrival("1001", "인천행 - ${it}방면", "인천", sec = 150),
                arrival("1001", "인천행 - ${it}방면", "인천", sec = 450),
            )
        }
        assertEquals(
            listOf("📍 서울역") + listOf("가", "나", "다", "라", "마").map { "🔵 1호선 $it 방면 2분, 7분" },
            ArrivalText.format("서울", arrivals, NOW).lines(),
        )
    }

    @Test
    fun `도착했다고 한 지 40초면 지금 도착, 7분이면 버린다`() {
        assertEquals("지금 도착 (대화행)", only(arrival(code = "1", age = 40)))
        assertEquals(null, only(arrival(code = "1", age = 7 * 60)))
    }

    @Test
    fun `barvlDt가 없을 때 코드별 유효 시간`() {
        assertEquals("지금 도착 (대화행)", only(arrival(code = "0", age = 90)))
        assertEquals(null, only(arrival(code = "0", age = 91)))
        for (code in listOf("3", "4", "5")) {
            assertEquals("곧 도착 (대화행)", only(arrival(code = code, age = 180)))
            assertEquals(null, only(arrival(code = code, age = 181)))
        }
        assertEquals(null, only(arrival(code = "2", age = 0)))
        assertEquals("8역 전 (대화행)", only(arrival(msg = "[8]번째 전역 (개봉)", age = 900)))
        assertEquals(null, only(arrival(msg = "[8]번째 전역 (개봉)", age = 901)))
        assertEquals("운행 중 (대화행)", only(arrival(msg = "운행 중")))
    }

    @Test
    fun `도착 시각이 지났으면 버리고 1분 미만이면 곧 도착`() {
        assertEquals("10:00 · 곧 도착 (대화행)", only(arrival(sec = 60, age = 60)))
        assertEquals(null, only(arrival(sec = 60, age = 61)))
        assertEquals("10:00 · 곧 도착 (대화행)", only(arrival(sec = 119, age = 60)))
        assertEquals("10:01 · 1분 남음 (대화행)", only(arrival(sec = 120, age = 60)))
    }

    @Test
    fun `급행은 행선지 뒤에 표시한다`() =
        assertEquals("10:05 · 5분 남음 (대화행 급행)", only(arrival(sec = 300).copy(btrainSttus = "급행")))

    @Test
    fun `묶음마다 유효한 열차 2대까지만`() {
        val text = ArrivalText.format(
            "금호",
            listOf(arrival(sec = 60, age = 600), arrival(sec = 120), arrival(sec = 240), arrival(sec = 360)),
            NOW,
        )
        assertEquals(
            listOf("📍 금호역", "🟠 3호선 약수 방면", "10:02 · 2분 남음 (대화행)", "10:04 · 4분 남음 (대화행)"),
            text.lines(),
        )
    }

    @Test
    fun `방면이 없으면 상하행을, 모르는 호선이면 기본 표시를 쓴다`() {
        val text = ArrivalText.format("시청", listOf(arrival("9999", "성수행", "성수", sec = 120)), NOW)
        assertEquals("🚇 상행", text.lines()[1])
    }

    @Test
    fun `보여줄 열차가 없으면 정보 없음`() {
        assertEquals("📍 금호역\n실시간 정보가 없어요", ArrivalText.format("금호", emptyList(), NOW))
        assertEquals(
            "📍 금호역\n실시간 정보가 없어요",
            ArrivalText.format("금호", listOf(arrival(code = "1", age = 420)), NOW),
        )
    }

    @Test
    fun `생성 시각을 읽을 수 없는 항목은 그 항목만 버린다`() =
        assertEquals(null, only(arrival(sec = 300, made = "")))

    @Test
    fun `역 이름에 역을 두 번 붙이지 않는다`() {
        assertEquals("📍 서울역", ArrivalText.stationLine("서울역"))
        assertEquals("📍 천호역", ArrivalText.stationLine("천호(풍납토성)"))
    }

    /** 열차 하나만 넣었을 때의 열차 줄. 버려졌으면 null. */
    private fun only(a: Arrival): String? =
        ArrivalText.format("금호", listOf(a), NOW).lines().getOrNull(2)

    private fun arrival(
        line: String = "1003",
        route: String = "대화행 - 약수방면",
        to: String = "대화",
        sec: Int = 0,
        code: String = "99",
        msg: String = "",
        age: Long = 0,
        made: String = NOW.minusSeconds(age).plusSeconds(9 * 3600).toString().take(19).replace("T", " "),
    ) = Arrival(line, "상행", route, to, sec.toString(), msg, code, "일반", made)

    private companion object {
        val NOW: Instant = at("2026-12-30T10:00:00")
        fun at(seoul: String): Instant = OffsetDateTime.parse("$seoul+09:00").toInstant()
    }
}
