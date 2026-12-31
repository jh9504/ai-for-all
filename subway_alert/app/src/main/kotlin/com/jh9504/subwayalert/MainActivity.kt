package com.jh9504.subwayalert

import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch

/** 권한과 API 키 상태, "지금 확인" 버튼. */
class MainActivity : ComponentActivity() {
    private lateinit var checkButton: Button
    private var keyDialog: AlertDialog? = null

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
        findViewById<Button>(R.id.edit_key).setOnClickListener { editKey() }
        if (savedInstanceState == null && !Permissions.allGranted(this)) {
            firstRequest.launch(Permissions.REQUESTED)
        }
        // 화면을 돌리거나 해서 다시 만들어져도 입력하던 키를 잃지 않는다.
        savedInstanceState?.getBundle(KEY_DIALOG)?.let { editKey().onRestoreInstanceState(it) }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        keyDialog?.takeIf { it.isShowing }?.let { outState.putBundle(KEY_DIALOG, it.onSaveInstanceState()) }
    }

    override fun onDestroy() {
        keyDialog?.dismiss()
        super.onDestroy()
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

    private fun editKey(): AlertDialog {
        val view = layoutInflater.inflate(R.layout.dialog_api_key, null)
        val input = view.findViewById<EditText>(R.id.api_key_input)
        return AlertDialog.Builder(this)
            .setTitle(R.string.key_title)
            .setView(view)
            .setPositiveButton(R.string.save) { _, _ ->
                // 비워 두고 저장하면 원래 키를 그대로 둔다.
                if (input.text.isNotBlank()) ApiKey.save(this, input.text.toString())
                showStatus()
            }
            .setNegativeButton(R.string.cancel, null)
            .show()
            .also { keyDialog = it }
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
        val hasKey = ApiKey.get(this).isNotEmpty()
        findViewById<TextView>(R.id.key_status).setText(if (hasKey) R.string.key_ok else R.string.key_missing)
        findViewById<Button>(R.id.edit_key).setText(if (hasKey) R.string.key_change else R.string.key_enter)

        val granted = Permissions.allGranted(this)
        findViewById<Button>(R.id.grant).visibility = if (granted) View.GONE else View.VISIBLE
        checkButton.isEnabled = granted && hasKey
    }

    private fun openSettings() = startActivity(
        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null))
    )

    private companion object {
        const val KEY_DIALOG = "key_dialog"
    }
}
