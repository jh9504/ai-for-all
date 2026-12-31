package com.jh9504.subwayalert

import android.content.Context
import java.io.File

/**
 * 서울시 API 키. 앱에서 입력한 키를 먼저 쓰고, 없으면 빌드할 때 local.properties에서 넣은 키를 쓴다.
 *
 * 입력한 키는 앱 전용 저장소 중 클라우드 백업에서 빠지는 곳에 둔다.
 */
object ApiKey {
    fun get(context: Context): String =
        file(context).takeIf { it.exists() }?.readText().orEmpty().ifEmpty { BuildConfig.SEOUL_API_KEY }

    fun save(context: Context, input: String) {
        // 붙여 넣을 때 섞이는 빈칸과 줄바꿈을 뺀다.
        file(context).writeText(input.filterNot(Char::isWhitespace))
    }

    private fun file(context: Context) = File(context.noBackupFilesDir, "api_key")
}
