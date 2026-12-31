package com.jh9504.subwayalert

import android.app.KeyguardManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.withResumed
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/**
 * 앱 아이콘, 위젯, 타일이 띄우는 투명 화면. 확인이 끝나면 스스로 닫힌다.
 *
 * 잠금화면에서는 알림 내용이 가려질 수 있으므로 닫지 않고 결과를 이 화면에 보여준다.
 * 잠겨 있지 않을 때 앱 아이콘으로 열면 첫 화면으로 넘긴다. 갤럭시의 측면 버튼에는 앱 아이콘과
 * 같은 화면만 지정할 수 있어서, 아이콘도 이 화면을 거쳐야 잠긴 채로 확인할 수 있다.
 */
class CheckActivity : ComponentActivity() {
    private var result: String? = null
    private var screenTimer: Job? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        val clear = SystemBarStyle.dark(Color.TRANSPARENT) // 시스템 바 자리만 불투명하게 남지 않게 한다.
        enableEdgeToEdge(clear, clear)
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_check)
        val shown = savedInstanceState?.getString(RESULT)
        if (shown != null) showResult(shown) else begin()
    }

    /** 결과가 떠 있을 때 버튼을 다시 누르면 새로 확인한다. */
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        begin()
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putString(RESULT, result)
    }

    override fun onStop() {
        super.onStop()
        // 남겨 두면 다음에 화면을 켤 때 잠금화면을 가린다.
        if (result != null && !isChangingConfigurations) finish()
    }

    private fun begin() {
        val fromIcon = intent.action == Intent.ACTION_MAIN
        if (!Permissions.allGranted(this) || (fromIcon && !isLocked())) {
            startActivity(MainActivity.intent(this, checkNow = fromIcon))
            finish()
            return
        }
        result = null
        // 잠금화면 위에서는 조작이 없으면 10초 만에 화면이 꺼지므로, 확인하고 읽는 동안 켜 둔다.
        screenTimer?.cancel()
        findViewById<View>(R.id.root).keepScreenOn = true
        findViewById<View>(R.id.card).visibility = View.GONE
        findViewById<View>(R.id.progress).visibility = View.VISIBLE
        lifecycleScope.launch {
            // 화면에 보이는 상태가 된 뒤에 시작해야 "앱 사용 중" 위치 권한이 적용된다.
            val text = withResumed { SubwayCheck.start(this@CheckActivity) }.await()
            if (isLocked() && lifecycle.currentState.isAtLeast(Lifecycle.State.STARTED)) showResult(text) else finish()
        }
    }

    private fun showResult(text: String) {
        result = text
        findViewById<View>(R.id.progress).visibility = View.GONE
        findViewById<TextView>(R.id.result).text = text
        findViewById<View>(R.id.card).visibility = View.VISIBLE
        findViewById<View>(R.id.close).setOnClickListener { finish() }
        findViewById<View>(R.id.root).apply {
            setBackgroundColor(getColor(R.color.scrim))
            setOnClickListener { finish() }
            keepScreenOn = true
            // 주머니에서 잘못 눌렸을 때 계속 켜져 있지 않게 한다.
            screenTimer = lifecycleScope.launch {
                delay(READING_TIME_MS)
                keepScreenOn = false
            }
        }
    }

    private fun isLocked() = getSystemService(KeyguardManager::class.java).isKeyguardLocked

    companion object {
        private const val RESULT = "result"
        private const val READING_TIME_MS = 30_000L

        fun intent(context: Context): Intent =
            Intent(context, CheckActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    }
}
