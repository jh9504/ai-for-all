package com.jh9504.subwayalert

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.widget.RemoteViews

/** 홈 화면 1x1 버튼. */
class SubwayWidget : AppWidgetProvider() {

    override fun onUpdate(context: Context, manager: AppWidgetManager, appWidgetIds: IntArray) {
        val check = PendingIntent.getActivity(
            context,
            0,
            CheckActivity.intent(context),
            PendingIntent.FLAG_IMMUTABLE,
        )
        val views = RemoteViews(context.packageName, R.layout.widget)
        views.setOnClickPendingIntent(android.R.id.background, check)
        manager.updateAppWidget(appWidgetIds, views)
    }
}
