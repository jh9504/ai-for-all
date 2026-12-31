package com.jh9504.subwayalert

import android.content.Context
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.withResumed
import kotlinx.coroutines.launch

/** 위젯과 타일이 띄우는 투명 화면. 확인이 끝나면 스스로 닫힌다. */
class CheckActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (!Permissions.allGranted(this)) {
            startActivity(Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            finish()
            return
        }
        setContentView(R.layout.activity_check)
        lifecycleScope.launch {
            // 화면에 보이는 상태가 된 뒤에 시작해야 "앱 사용 중" 위치 권한이 적용된다.
            withResumed { SubwayCheck.start(this@CheckActivity) }.join()
            finish()
        }
    }

    companion object {
        fun intent(context: Context): Intent =
            Intent(context, CheckActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    }
}
