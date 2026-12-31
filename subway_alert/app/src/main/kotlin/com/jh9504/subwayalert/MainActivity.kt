package com.jh9504.subwayalert

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.widget.Button
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch

/** 권한 상태와 "지금 확인" 버튼. */
class MainActivity : ComponentActivity() {
    private lateinit var checkButton: Button

    private val firstRequest =
        registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { showStatus() }

    private val buttonRequest =
        registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
            showStatus()
            // 여러 번 거부하면 시스템이 창을 더 띄우지 않으므로 설정 화면으로 보낸다.
            val blocked = Permissions.REQUESTED.none(::shouldShowRequestPermissionRationale)
            if (!Permissions.allGranted(this) && blocked) openSettings()
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge() // 시스템 바의 배경과 아이콘 색을 버전에 상관없이 맞춘다.
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        checkButton = findViewById(R.id.check_now)
        checkButton.setOnClickListener { check() }
        findViewById<Button>(R.id.grant).setOnClickListener { buttonRequest.launch(Permissions.REQUESTED) }
        if (savedInstanceState == null && !Permissions.allGranted(this)) {
            firstRequest.launch(Permissions.REQUESTED)
        }
    }

    override fun onResume() {
        super.onResume()
        showStatus()
    }

    private fun check() {
        lifecycleScope.launch {
            checkButton.isEnabled = false
            checkButton.setText(R.string.checking)
            SubwayCheck.start(this@MainActivity).join()
            checkButton.setText(R.string.check_now)
            showStatus()
        }
    }

    private fun showStatus() {
        findViewById<TextView>(R.id.location_status).setText(
            when {
                Permissions.preciseLocation(this) -> R.string.location_ok
                Permissions.approximateLocation(this) -> R.string.location_approximate
                else -> R.string.location_missing
            }
        )
        findViewById<TextView>(R.id.notification_status).setText(
            if (Permissions.notifications(this)) R.string.notification_ok else R.string.notification_missing
        )
        val ready = Permissions.allGranted(this)
        findViewById<Button>(R.id.grant).visibility = if (ready) View.GONE else View.VISIBLE
        checkButton.isEnabled = ready
    }

    private fun openSettings() = startActivity(
        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null))
    )
}
