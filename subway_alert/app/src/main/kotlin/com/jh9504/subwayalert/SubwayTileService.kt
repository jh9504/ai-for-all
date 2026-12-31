package com.jh9504.subwayalert

import android.annotation.SuppressLint
import android.app.PendingIntent
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService

/** 빠른 설정 타일. */
class SubwayTileService : TileService() {

    override fun onStartListening() {
        // 켜고 끄는 타일이 아니라 누르는 버튼이므로 늘 꺼진 모양으로 둔다(기본값은 켜진 모양).
        qsTile?.apply {
            state = Tile.STATE_INACTIVE
            updateTile()
        }
    }

    @SuppressLint("StartActivityAndCollapseDeprecated") // API 33 이하에는 Intent를 받는 버전만 있다.
    override fun onClick() {
        val intent = CheckActivity.intent(this)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startActivityAndCollapse(PendingIntent.getActivity(this, 0, intent, PendingIntent.FLAG_IMMUTABLE))
        } else {
            @Suppress("DEPRECATION")
            startActivityAndCollapse(intent)
        }
    }
}
