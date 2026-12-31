package com.jh9504.subwayalert

import android.content.Context
import android.util.Log
import androidx.core.content.edit
import com.jh9504.subwayalert.core.ArrivalResponse
import com.jh9504.subwayalert.core.ArrivalText
import com.jh9504.subwayalert.core.Stations
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.withContext
import java.io.IOException
import java.time.Instant

/** 버튼 한 번에 해당하는 일: 위치 → 가장 가까운 역 → 도착 정보 → 알림. */
object SubwayCheck {
    private const val TAG = "SubwayCheck"

    // 화면이 회전하거나 닫혀도 하던 확인은 끝까지 해서 알림을 남긴다.
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private var running: Deferred<String>? = null

    /** 알림에 띄운 문구를 돌려준다. 메인 스레드에서 부른다. 이미 확인 중이면 새로 시작하지 않고 그 작업을 돌려준다. */
    fun start(context: Context): Deferred<String> {
        running?.takeIf { it.isActive }?.let { return it }
        val app = context.applicationContext
        return scope.async {
            val text = try {
                resolve(app)
            } catch (e: Exception) {
                // 예외 메시지에는 키가 든 URL이 섞일 수 있어 종류만 남긴다.
                Log.w(TAG, "check failed: ${e.javaClass.name}")
                "조회 실패: 알 수 없는 오류 (${e.javaClass.simpleName})"
            }
            ArrivalNotification.show(app, text)
            text
        }.also { running = it }
    }

    private suspend fun resolve(context: Context): String {
        val recent = RecentCall(context)
        if (recent.isTooSoon()) return recent.text ?: "방금 조회했어요. 잠시 뒤에 다시 눌러 주세요"
        val key = ApiKey.get(context).ifEmpty { return "API 키가 없어요. 앱을 열어 입력해 주세요" }

        val location = Locator(context).locate() ?: return "위치를 찾지 못했어요"
        val station = withContext(Dispatchers.Default) {
            Stations.parse(context.assets.open("stations.json").bufferedReader().use { it.readText() })
                .nearest(location.latitude, location.longitude)
        } ?: return "근처에 역이 없어요"

        recent.markCalled()
        val text = try {
            val response = withContext(Dispatchers.IO) { ArrivalApi(key).fetch(station.apiName) }
            when (response) {
                is ArrivalResponse.Ok -> ArrivalText.format(station.name, response.arrivals, Instant.now())
                is ArrivalResponse.ApiError -> failure(station.name, "API 오류 (${response.code})")
                ArrivalResponse.Unreadable -> failure(station.name, "API 응답을 읽을 수 없어요")
            }
        } catch (e: HttpStatusException) {
            failure(station.name, "API 오류 (HTTP ${e.status})")
        } catch (_: IOException) {
            failure(station.name, "인터넷 연결에 실패했어요")
        }
        recent.text = text
        return text
    }

    private fun failure(stationName: String, reason: String) =
        ArrivalText.stationLine(stationName) + "\n" + reason
}

/** 마지막 API 호출. 앱이 종료됐다가 다시 떠도 5초 제한을 지키도록 저장해 둔다. */
private class RecentCall(context: Context) {
    private val prefs = context.getSharedPreferences("recent_call", Context.MODE_PRIVATE)

    fun isTooSoon(): Boolean =
        System.currentTimeMillis() - prefs.getLong(CALLED_AT, 0) in 0 until MIN_INTERVAL_MS

    // 호출 직후 프로세스가 죽어도 남도록 바로 쓴다.
    suspend fun markCalled() {
        withContext(Dispatchers.IO) {
            prefs.edit(commit = true) {
                putLong(CALLED_AT, System.currentTimeMillis())
                remove(TEXT)
            }
        }
    }

    var text: String?
        get() = prefs.getString(TEXT, null)
        set(value) = prefs.edit { putString(TEXT, value) }

    private companion object {
        const val CALLED_AT = "called_at"
        const val TEXT = "text"
        const val MIN_INTERVAL_MS = 5_000L
    }
}
