package com.jh9504.subwayalert

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat

object Permissions {
    /** 정확한 위치는 대략적인 위치와 함께 요청해야 한다(Android 12 이상). */
    val REQUESTED: Array<String> = buildList {
        add(Manifest.permission.ACCESS_COARSE_LOCATION)
        add(Manifest.permission.ACCESS_FINE_LOCATION)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) add(Manifest.permission.POST_NOTIFICATIONS)
    }.toTypedArray()

    fun preciseLocation(context: Context) = granted(context, Manifest.permission.ACCESS_FINE_LOCATION)

    fun approximateLocation(context: Context) = granted(context, Manifest.permission.ACCESS_COARSE_LOCATION)

    fun notifications(context: Context) = NotificationManagerCompat.from(context).areNotificationsEnabled()

    fun allGranted(context: Context) = preciseLocation(context) && notifications(context)

    private fun granted(context: Context, permission: String) =
        ContextCompat.checkSelfPermission(context, permission) == PackageManager.PERMISSION_GRANTED
}
