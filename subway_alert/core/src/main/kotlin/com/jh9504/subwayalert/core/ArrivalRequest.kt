package com.jh9504.subwayalert.core

import java.net.URLEncoder

object ArrivalRequest {
    const val BASE_URL = "http://swopenapi.seoul.go.kr"

    fun url(key: String, apiName: String, baseUrl: String = BASE_URL): String =
        "$baseUrl/api/subway/${pathSegment(key)}/json/realtimeStationArrival/0/30/${pathSegment(apiName)}"

    /** URLEncoder는 빈칸을 "+"로 바꾸는데 경로에서는 글자 그대로 "+"가 되므로 %20으로 고친다. */
    private fun pathSegment(value: String): String =
        URLEncoder.encode(value, "UTF-8").replace("+", "%20")
}
