package com.jh9504.subwayalert

import android.annotation.SuppressLint
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat

object ArrivalNotification {
    private const val CHANNEL_ID = "arrivals"
    private const val NOTIFICATION_ID = 1

    /** 항상 같은 알림을 덮어쓴다. */
    @SuppressLint("MissingPermission") // 권한이 없으면 확인을 시작하지 않는다. 그사이 회수되면 무시된다.
    fun show(context: Context, text: String) {
        val manager = NotificationManagerCompat.from(context)
        manager.createNotificationChannel(channel(context))
        val openApp = PendingIntent.getActivity(
            context,
            0,
            Intent(context, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE,
        )
        manager.notify(
            NOTIFICATION_ID,
            NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_train)
                .setContentTitle(context.getString(R.string.app_name))
                .setContentText(text.replace("\n", " "))
                .setStyle(NotificationCompat.BigTextStyle().bigText(text))
                .setContentIntent(openApp)
                .build(),
        )
    }

    /** 화면 위에 바로 펼쳐지도록 중요도는 높게, 직접 누른 버튼의 결과이므로 소리와 진동은 없게 한다. */
    private fun channel(context: Context) = NotificationChannel(
        CHANNEL_ID,
        context.getString(R.string.channel_name),
        NotificationManager.IMPORTANCE_HIGH,
    ).apply {
        setSound(null, null)
        enableVibration(false)
    }
}
