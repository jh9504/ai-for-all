package com.jh9504.subwayalert

import com.jh9504.subwayalert.core.ArrivalRequest
import com.jh9504.subwayalert.core.ArrivalResponse
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** HTTP 상태가 200이 아니다. */
class HttpStatusException(val status: Int) : IOException()

/** 서울시 실시간 도착 API. 예외 메시지에는 키가 든 URL이 들어갈 수 있으므로 화면에 그대로 보여주지 않는다. */
class ArrivalApi(private val key: String, private val baseUrl: String = ArrivalRequest.BASE_URL) {

    /** 막히는(blocking) 호출이다. */
    @Throws(IOException::class)
    fun fetch(apiName: String): ArrivalResponse {
        val connection = URL(ArrivalRequest.url(key, apiName, baseUrl)).openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = TIMEOUT_MS
            connection.readTimeout = TIMEOUT_MS
            connection.instanceFollowRedirects = false // 키가 든 주소를 다른 곳으로 넘기지 않는다.
            connection.useCaches = false
            if (connection.responseCode != HttpURLConnection.HTTP_OK) {
                throw HttpStatusException(connection.responseCode)
            }
            return ArrivalResponse.parse(connection.inputStream.bufferedReader().use { it.readText() })
        } finally {
            connection.disconnect()
        }
    }

    private companion object {
        const val TIMEOUT_MS = 5_000
    }
}
