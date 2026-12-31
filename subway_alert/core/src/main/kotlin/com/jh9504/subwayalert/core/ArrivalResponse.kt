package com.jh9504.subwayalert.core

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.contentOrNull

/** `realtimeArrivalList`의 항목 하나. 필드 뜻은 SPEC.md 4장. */
data class Arrival(
    val subwayId: String,
    val updnLine: String,
    val trainLineNm: String,
    val bstatnNm: String,
    val barvlDt: String,
    val arvlMsg2: String,
    val arvlCd: String,
    val btrainSttus: String,
    val recptnDt: String,
)

sealed interface ArrivalResponse {
    /** 정상 응답. 정보가 없으면 [arrivals]가 비어 있다. */
    data class Ok(val arrivals: List<Arrival>) : ArrivalResponse

    /** 서버가 오류 코드를 돌려줬다. */
    data class ApiError(val code: String) : ArrivalResponse

    /** 본문이 비었거나 해석할 수 없다. */
    data object Unreadable : ArrivalResponse

    companion object {
        private const val OK = "INFO-000"
        private const val NO_DATA = "INFO-200"
        private val CODE_IN_TEXT = Regex("(?:INFO|ERROR)-\\d+")

        fun parse(body: String): ArrivalResponse {
            val root = runCatching { Json.parseToJsonElement(body) }.getOrNull() as? JsonObject
                // 키 오류 등에서는 JSON을 요청해도 XML이 올 수 있어 코드만이라도 찾는다.
                ?: return CODE_IN_TEXT.find(body)?.let { fromCode(it.value) } ?: Unreadable

            // 오류일 때는 errorMessage로 감싸지 않고 최상위에 code를 두기도 한다.
            val code = (root["errorMessage"] as? JsonObject)?.text("code").orEmpty()
                .ifEmpty { root.text("code") }
            if (code.isNotEmpty() && code != OK) return fromCode(code)

            val list = root["realtimeArrivalList"] as? JsonArray ?: return Ok(emptyList())
            return Ok(list.filterIsInstance<JsonObject>().map(::toArrival))
        }

        private fun fromCode(code: String): ArrivalResponse =
            if (code == OK || code == NO_DATA) Ok(emptyList()) else ApiError(code)

        private fun toArrival(o: JsonObject) = Arrival(
            subwayId = o.text("subwayId"),
            updnLine = o.text("updnLine"),
            trainLineNm = o.text("trainLineNm"),
            bstatnNm = o.text("bstatnNm"),
            barvlDt = o.text("barvlDt"),
            arvlMsg2 = o.text("arvlMsg2"),
            arvlCd = o.text("arvlCd"),
            btrainSttus = o.text("btrainSttus"),
            recptnDt = o.text("recptnDt"),
        )

        private fun JsonObject.text(key: String): String =
            (this[key] as? JsonPrimitive)?.contentOrNull.orEmpty()
    }
}
