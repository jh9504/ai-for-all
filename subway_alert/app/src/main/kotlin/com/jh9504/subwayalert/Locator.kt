package com.jh9504.subwayalert

import android.annotation.SuppressLint
import android.content.Context
import android.location.Location
import android.os.SystemClock
import com.google.android.gms.location.CurrentLocationRequest
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import com.google.android.gms.tasks.CancellationTokenSource
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.time.Duration
import kotlin.time.Duration.Companion.minutes
import kotlin.time.Duration.Companion.nanoseconds
import kotlin.time.Duration.Companion.seconds

/** 현재 위치. 권한은 호출하기 전에 확인한다. */
class Locator(context: Context) {
    private val client = LocationServices.getFusedLocationProviderClient(context)

    suspend fun locate(): Location? =
        attempt(CURRENT_TIMEOUT) { current() }
            ?: attempt(LAST_TIMEOUT) { last() }?.takeIf { it.age() <= LAST_MAX_AGE }

    @OptIn(ExperimentalCoroutinesApi::class) // 취소되면 위치 요청도 멈추게 하는 await
    @SuppressLint("MissingPermission")
    private suspend fun current(): Location? {
        val request = CurrentLocationRequest.Builder()
            .setPriority(Priority.PRIORITY_HIGH_ACCURACY)
            .setDurationMillis(CURRENT_TIMEOUT.inWholeMilliseconds)
            // 기본값(1분)은 이동 중에 지난 역을 가리킬 수 있다.
            .setMaxUpdateAgeMillis(CURRENT_MAX_AGE.inWholeMilliseconds)
            .build()
        val cancellation = CancellationTokenSource()
        return client.getCurrentLocation(request, cancellation.token).await(cancellation)
    }

    @SuppressLint("MissingPermission")
    private suspend fun last(): Location? = client.lastLocation.await()

    private suspend fun attempt(timeout: Duration, block: suspend () -> Location?): Location? =
        withTimeoutOrNull(timeout) {
            try {
                block()
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                null // 권한 회수, Play 서비스 오류 등. 호출한 쪽에는 "못 찾음"으로 충분하다.
            }
        }

    private fun Location.age(): Duration =
        (SystemClock.elapsedRealtimeNanos() - elapsedRealtimeNanos).nanoseconds

    private companion object {
        val CURRENT_TIMEOUT = 8.seconds
        val CURRENT_MAX_AGE = 10.seconds
        val LAST_TIMEOUT = 1.seconds
        val LAST_MAX_AGE = 2.minutes
    }
}
