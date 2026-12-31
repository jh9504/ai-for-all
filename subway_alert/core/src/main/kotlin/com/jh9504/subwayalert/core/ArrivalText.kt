package com.jh9504.subwayalert.core

import java.time.Instant
import java.time.LocalDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException

/**
 * 도착 정보를 알림 본문으로 바꾼다. 규칙은 SPEC.md 6~8장.
 *
 * 갤럭시는 알림 본문을 10줄에서 자르므로 방면 수가 늘수록 줄을 아끼는 형식을 쓴다.
 */
object ArrivalText {
    const val NO_REALTIME = "실시간 정보가 없어요"

    private val SEOUL = ZoneId.of("Asia/Seoul")
    private val RECEIVED = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
    private val CLOCK = DateTimeFormatter.ofPattern("HH:mm")
    private const val MAX_TRAINS = 2

    private val LINES = mapOf(
        "1001" to "🔵 1호선", "1002" to "🟢 2호선", "1003" to "🟠 3호선",
        "1004" to "🔵 4호선", "1005" to "🟣 5호선", "1006" to "🟤 6호선",
        "1007" to "🟢 7호선", "1008" to "🔴 8호선", "1009" to "🟡 9호선",
        "1032" to "🟣 GTX-A", "1063" to "🟢 경의중앙선", "1065" to "🔵 공항철도",
        "1067" to "🟢 경춘선", "1075" to "🟡 수인분당선", "1077" to "🔴 신분당선",
        "1081" to "🔵 경강선", "1092" to "🟢 우이신설선", "1093" to "🟢 서해선",
        "1094" to "🔵 신림선",
    )

    private class Train(val to: String, val clock: String, val left: String)

    fun format(stationName: String, arrivals: List<Arrival>, now: Instant): String {
        val groups = arrivals
            .mapNotNull { a -> read(a, now)?.let { a to it } }
            .groupBy({ (a, _) -> heading(a) }, { it })
            .entries
            .sortedBy { (_, rows) -> rows.first().first.subwayId.toIntOrNull() ?: Int.MAX_VALUE }
            .map { (head, rows) -> head to rows.take(MAX_TRAINS).map { it.second } }

        val body = groups.map { (head, trains) ->
            when {
                groups.size <= 2 -> (listOf(head) + trains.map(::fullLine)).joinToString("\n")
                groups.size <= 4 -> head + "\n" + trains.joinToString(" · ", transform = ::shortText)
                else -> head + " " + trains.joinToString(", ") { it.left }
            }
        }
        return (listOf(stationLine(stationName)) + body.ifEmpty { listOf(NO_REALTIME) })
            .joinToString("\n")
    }

    fun stationLine(stationName: String): String =
        "📍 " + stationName.substringBefore("(").removeSuffix("역") + "역"

    private fun heading(a: Arrival): String {
        val way = a.trainLineNm.split(" - ").getOrNull(1).orEmpty().ifEmpty { a.updnLine }
            .substringBefore("(").trim()
        val spaced = if (way.endsWith("방면")) way.removeSuffix("방면").trimEnd() + " 방면" else way
        return (LINES[a.subwayId] ?: "🚇") + " " + spaced
    }

    private fun fullLine(t: Train): String =
        (if (t.clock.isEmpty()) "" else t.clock + " · ") +
            t.left + (if (t.left.endsWith("분")) " 남음" else "") + " (" + t.to + ")"

    private fun shortText(t: Train): String =
        (if (t.clock.isEmpty()) "" else t.clock + " ") + t.to + " " + t.left

    /** 보여줄 필요가 없는(이미 떠났거나 오래된) 항목은 null. */
    private fun read(a: Arrival, now: Instant): Train? {
        val made = try {
            LocalDateTime.parse(a.recptnDt, RECEIVED).atZone(SEOUL).toInstant()
        } catch (_: DateTimeParseException) {
            return null // 언제 만들어진 정보인지 모르면 남은 시간을 믿을 수 없다.
        }
        val to = a.bstatnNm + "행" +
            if (a.btrainSttus.isEmpty() || a.btrainSttus == "일반") "" else " " + a.btrainSttus

        val seconds = a.barvlDt.toLongOrNull() ?: 0
        if (seconds != 0L) {
            // recptnDt가 현재보다 늦으므로 barvlDt를 그대로 쓰지 않고 도착 시각부터 구한다.
            val at = made.plusSeconds(seconds)
            val minutes = Math.floorDiv(at.toEpochMilli() - now.toEpochMilli(), 60_000L)
            if (minutes < 0) return null
            return Train(
                to = to,
                clock = CLOCK.format(at.atZone(SEOUL)),
                left = if (minutes < 1) "곧 도착" else "${minutes}분",
            )
        }

        val age = (now.toEpochMilli() - made.toEpochMilli()) / 1000.0
        if (a.arvlCd == "2" || age > 900) return null
        val left = when (a.arvlCd) {
            "0", "1" -> if (age > 90) return null else "지금 도착"
            "3", "4", "5" -> if (age > 180) return null else "곧 도착"
            else -> stationsAway(a.arvlMsg2)?.let { "${it}역 전" } ?: a.arvlMsg2
        }
        return Train(to = to, clock = "", left = left)
    }

    /** "[8]번째 전역 (개봉)" → 8 */
    private fun stationsAway(message: String): Int? =
        Regex("^\\s*\\[?(\\d+)").find(message)?.groupValues?.get(1)?.toIntOrNull()?.takeIf { it != 0 }
}
