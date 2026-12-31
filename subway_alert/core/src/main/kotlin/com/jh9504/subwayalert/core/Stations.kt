package com.jh9504.subwayalert.core

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.double
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlin.math.asin
import kotlin.math.cos
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/** [name]은 화면에, [apiName]은 API 호출에 쓴다. 이름이 같은 다른 역(양평, 신촌)이 있어 이름은 고유하지 않다. */
data class Station(val name: String, val apiName: String, val lat: Double, val lon: Double)

class Stations(private val all: List<Station>) {

    /** 직선거리로 가장 가까운 역. [maxMeters] 안에 없으면 null. */
    fun nearest(lat: Double, lon: Double, maxMeters: Double = MAX_METERS): Station? =
        all.map { it to distanceMeters(lat, lon, it.lat, it.lon) }
            .minByOrNull { it.second }
            ?.takeIf { it.second <= maxMeters }
            ?.first

    companion object {
        const val MAX_METERS = 2_000.0

        fun parse(json: String): Stations = Stations(
            Json.parseToJsonElement(json).jsonArray.map {
                val o = it.jsonObject
                Station(
                    name = o.getValue("name").jsonPrimitive.content,
                    apiName = o.getValue("apiName").jsonPrimitive.content,
                    lat = o.getValue("lat").jsonPrimitive.double,
                    lon = o.getValue("lon").jsonPrimitive.double,
                )
            }
        )
    }
}

internal fun distanceMeters(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
    val dLat = Math.toRadians(lat2 - lat1)
    val dLon = Math.toRadians(lon2 - lon1)
    val a = sin(dLat / 2).pow(2) +
        cos(Math.toRadians(lat1)) * cos(Math.toRadians(lat2)) * sin(dLon / 2).pow(2)
    return 2 * 6_371_000.0 * asin(sqrt(a))
}
