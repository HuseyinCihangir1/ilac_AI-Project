package com.ilacai.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.VibrationEffect
import android.os.Vibrator
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout
import org.json.JSONObject
import java.io.OutputStreamWriter
import java.io.PrintWriter
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : AppCompatActivity() {

    companion object {
        const val CHANNEL_ID = "ilacai_reminders"
    }

    private lateinit var webView: WebView
    private lateinit var swipeRefresh: SwipeRefreshLayout
    private var uploadMessage: ValueCallback<Array<Uri>>? = null

    // Modern Android ActivityResultLauncher for File & Camera Chooser
    private val fileChooserLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (uploadMessage == null) return@registerForActivityResult
        var results: Array<Uri>? = null
        if (result.resultCode == RESULT_OK && result.data != null) {
            val data = result.data
            val dataString = data?.dataString
            val clipData = data?.clipData
            if (clipData != null) {
                results = Array(clipData.itemCount) { i ->
                    clipData.getItemAt(i).uri
                }
            } else if (dataString != null) {
                results = arrayOf(Uri.parse(dataString))
            }
        }
        uploadMessage?.onReceiveValue(results)
        uploadMessage = null
    }

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (!isGranted) {
            Toast.makeText(this, "Fotoğrafla ilaç tanıma için kamera izni önerilir.", Toast.LENGTH_SHORT).show()
        }
    }

    private val notifPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (!isGranted) {
            Toast.makeText(this, "İlaç saatlerinizde hatırlatma alabilmek için bildirim izni önerilir.", Toast.LENGTH_SHORT).show()
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Enable Hardware Acceleration for 0ms ultra-smooth rendering & touch responsiveness
        window.setFlags(
            android.view.WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED,
            android.view.WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED
        )

        setContentView(R.layout.activity_main)

        createNotificationChannel()

        webView = findViewById(R.id.webView)
        webView.setLayerType(android.view.View.LAYER_TYPE_HARDWARE, null)
        swipeRefresh = findViewById(R.id.swipeRefresh)

        // Request camera and notification permissions
        checkPermissions()

        // Setup Modern Back Press Handler
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })

        // Configure WebView - Crucial: allow cross-origin and file requests without restriction
        with(webView.settings) {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = true
            allowContentAccess = true
            allowFileAccessFromFileURLs = true
            allowUniversalAccessFromFileURLs = true
            mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
            useWideViewPort = true
            loadWithOverviewMode = true
            cacheMode = WebSettings.LOAD_NO_CACHE
        }

        // Bridge to native Android (Toast, Vibration, Native Network Fallback)
        webView.addJavascriptInterface(WebAppInterface(this), "Android")

        webView.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                swipeRefresh.isRefreshing = false
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                mWebView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                uploadMessage?.onReceiveValue(null)
                uploadMessage = filePathCallback

                val intent = fileChooserParams?.createIntent()
                return try {
                    if (intent != null) {
                        fileChooserLauncher.launch(intent)
                        true
                    } else {
                        false
                    }
                } catch (e: Exception) {
                    uploadMessage = null
                    Toast.makeText(this@MainActivity, "Dosya seçici açılamadı", Toast.LENGTH_SHORT).show()
                    false
                }
            }
        }

        // Pull to refresh today's doses
        swipeRefresh.setOnRefreshListener {
            webView.reload()
        }

        // Load Senior-friendly Mobile Web App from Assets
        webView.loadUrl("file:///android_asset/index.html")
    }

    private fun checkPermissions() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            permissionLauncher.launch(Manifest.permission.CAMERA)
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                notifPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            }
        }
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val name = "İlaçAI Hatırlatıcıları"
            val descriptionText = "İlaç alma saati alarmları ve kalıcı kayan bildirimler"
            val importance = NotificationManager.IMPORTANCE_HIGH
            val channel = NotificationChannel(CHANNEL_ID, name, importance).apply {
                description = descriptionText
                enableVibration(true)
                vibrationPattern = longArrayOf(0, 3000) // 3 saniye yüksek titreşim
                setShowBadge(true)
                lockscreenVisibility = NotificationCompat.VISIBILITY_PUBLIC
            }
            val notificationManager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            notificationManager.createNotificationChannel(channel)
        }
    }

    inner class WebAppInterface(private val context: Context) {
        @JavascriptInterface
        fun showToast(message: String) {
            Toast.makeText(context, message, Toast.LENGTH_LONG).show()
        }

        @JavascriptInterface
        fun vibrate() {
            val vibrator = context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
            vibrator?.let {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    it.vibrate(VibrationEffect.createOneShot(100, VibrationEffect.DEFAULT_AMPLITUDE))
                } else {
                    @Suppress("DEPRECATION")
                    it.vibrate(100)
                }
            }
        }

        /**
         * Hatırlatma bildirimi: 3 saniye boyunca yüksek şekilde titrer ve yukarıdan kalıcı bildirim çıkar.
         */
        @JavascriptInterface
        fun triggerNotification(title: String, message: String) {
            runOnUiThread {
                try {
                    // 1. 3 Saniye Yüksek Titreşim (3000 ms)
                    val vibrator = context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
                    vibrator?.let {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            it.vibrate(VibrationEffect.createOneShot(3000, 255))
                        } else {
                            @Suppress("DEPRECATION")
                            it.vibrate(3000)
                        }
                    }

                    // 2. Yukarıdan Kayan Kalıcı (Ongoing) Bildirim
                    val intent = Intent(context, MainActivity::class.java).apply {
                        flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
                    }
                    val pendingIntent = PendingIntent.getActivity(
                        context,
                        0,
                        intent,
                        PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) PendingIntent.FLAG_IMMUTABLE else 0)
                    )

                    val builder = NotificationCompat.Builder(context, CHANNEL_ID)
                        .setSmallIcon(R.drawable.ic_launcher)
                        .setContentTitle(title)
                        .setContentText(message)
                        .setStyle(NotificationCompat.BigTextStyle().bigText(message))
                        .setPriority(NotificationCompat.PRIORITY_MAX)
                        .setDefaults(NotificationCompat.DEFAULT_ALL)
                        .setCategory(NotificationCompat.CATEGORY_ALARM)
                        .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                        .setOngoing(true) // Kalıcı Bildirim
                        .setAutoCancel(true)
                        .setContentIntent(pendingIntent)

                    val notificationManager = NotificationManagerCompat.from(context)
                    val notificationId = 1001 // Sabit kalıcı bildirim ID'si veya benzersiz ID
                    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
                        ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) {
                        notificationManager.notify(notificationId, builder.build())
                    }
                } catch (e: Exception) {
                    e.printStackTrace()
                }
            }
        }

        /**
         * Native Android HTTP fallback. Completely bypasses WebView CORS and file:// scheme restrictions.
         */
        @JavascriptInterface
        fun nativeFetch(method: String, urlString: String, body: String?, contentType: String?): String {
            return try {
                val url = URL(urlString)
                val conn = url.openConnection() as HttpURLConnection
                conn.requestMethod = method.uppercase()
                conn.connectTimeout = 3000
                conn.readTimeout = 25000
                if (!contentType.isNullOrEmpty()) {
                    conn.setRequestProperty("Content-Type", contentType)
                }
                if (method.equals("POST", ignoreCase = true) || method.equals("PUT", ignoreCase = true) || method.equals("DELETE", ignoreCase = true)) {
                    if (!body.isNullOrEmpty()) {
                        conn.doOutput = true
                        conn.outputStream.use { os ->
                            os.write(body.toByteArray(Charsets.UTF_8))
                        }
                    }
                }
                val statusCode = conn.responseCode
                val stream = if (statusCode in 200..299) conn.inputStream else (conn.errorStream ?: conn.inputStream)
                val responseText = stream?.bufferedReader()?.use { it.readText() } ?: ""
                JSONObject().apply {
                    put("status", statusCode)
                    put("ok", statusCode in 200..299)
                    put("body", responseText)
                }.toString()
            } catch (e: Exception) {
                JSONObject().apply {
                    put("status", 0)
                    put("ok", false)
                    put("error", e.message ?: "Ağ bağlantı hatası")
                }.toString()
            }
        }

        /**
         * Native Multipart Photo Upload fallback.
         */
        @JavascriptInterface
        fun nativeUpload(urlString: String, base64Data: String, filename: String): String {
            return try {
                val boundary = "===Boundary" + System.currentTimeMillis() + "==="
                val lineFeed = "\r\n"
                val url = URL(urlString)
                val conn = url.openConnection() as HttpURLConnection
                conn.requestMethod = "POST"
                conn.connectTimeout = 8000
                conn.readTimeout = 60000
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")

                val rawBytes = android.util.Base64.decode(base64Data, android.util.Base64.DEFAULT)
                val outputStream = conn.outputStream
                val writer = PrintWriter(OutputStreamWriter(outputStream, "UTF-8"), true)

                writer.append("--").append(boundary).append(lineFeed)
                writer.append("Content-Disposition: form-data; name=\"file\"; filename=\"").append(filename).append("\"").append(lineFeed)
                writer.append("Content-Type: image/jpeg").append(lineFeed)
                writer.append(lineFeed).flush()

                outputStream.write(rawBytes)
                outputStream.flush()

                writer.append(lineFeed).flush()
                writer.append("--").append(boundary).append("--").append(lineFeed).flush()
                writer.close()

                val statusCode = conn.responseCode
                val stream = if (statusCode in 200..299) conn.inputStream else (conn.errorStream ?: conn.inputStream)
                val responseText = stream?.bufferedReader()?.use { it.readText() } ?: ""
                JSONObject().apply {
                    put("status", statusCode)
                    put("ok", statusCode in 200..299)
                    put("body", responseText)
                }.toString()
            } catch (e: Exception) {
                JSONObject().apply {
                    put("status", 0)
                    put("ok", false)
                    put("error", e.message ?: "Fotoğraf yükleme hatası")
                }.toString()
            }
        }
    }
}
