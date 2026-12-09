import os, zipfile, textwrap

ROOT = "AimFF"

FILES = {
# ══════════════════════════════════════════════════════════════
"settings.gradle": """
pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "AimFF"
include ':app'
""",

# ══════════════════════════════════════════════════════════════
"build.gradle": """
plugins {
    id 'com.android.application' version '8.5.2' apply false
    id 'org.jetbrains.kotlin.android' version '1.9.24' apply false
}
""",

# ══════════════════════════════════════════════════════════════
"gradle.properties": """
org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
android.nonTransitiveRClass=true
kotlin.code.style=official
android.suppressUnsupportedCompileSdk=34
""",

# ══════════════════════════════════════════════════════════════
"gradle/wrapper/gradle-wrapper.properties": """
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\\://services.gradle.org/distributions/gradle-8.7-bin.zip
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
""",

# ══════════════════════════════════════════════════════════════
"app/build.gradle": """
plugins {
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
}

android {
    namespace 'com.sys.helper'
    compileSdk 34

    defaultConfig {
        applicationId "com.sys.helper"
        minSdk 26
        targetSdk 34
        versionCode 1
        versionName "1.0"
    }

    buildTypes {
        release {
            minifyEnabled true
            shrinkResources true
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'),
                          'proguard-rules.pro'
        }
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = '17' }
}

dependencies {
    implementation 'androidx.core:core-ktx:1.13.1'
    implementation 'androidx.appcompat:appcompat:1.7.0'
    implementation 'com.google.android.material:material:1.12.0'
    implementation 'dev.rikka.shizuku:api:13.1.5'
    implementation 'dev.rikka.shizuku:provider:13.1.5'
}
""",

# ══════════════════════════════════════════════════════════════
"app/proguard-rules.pro": """
-keep class rikka.shizuku.** { *; }
-keep class com.sys.helper.** { *; }
-renamesourcefileattribute SourceFile
-repackageclasses ''
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/AndroidManifest.xml": """
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW"/>
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE"/>
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION"/>
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>

    <application
        android:label="Servicio del Sistema"
        android:allowBackup="false"
        android:supportsRtl="true"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher"
        android:theme="@style/Theme.AimFF">

        <provider
            android:name="rikka.shizuku.ShizukuProvider"
            android:authorities="${applicationId}.shizuku"
            android:enabled="true"
            android:exported="true"
            android:multiprocess="false"
            android:permission="android.permission.INTERACT_ACROSS_USERS_FULL"/>

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:label="Servicio del Sistema">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>

        <service android:name=".OverlayService" android:exported="false"/>
        <service android:name=".ScreenCaptureService"
                 android:exported="false"
                 android:foregroundServiceType="mediaProjection"/>
    </application>
</manifest>
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/Config.kt": """
package com.sys.helper

object Config {
    var fovRadiusPx   = 220f
    var smoothing     = 10
    var aimSpeedMs    = 120
    var headshotRatio = 0.70f
    var jitterPx      = 2.5f

    var humanMissRate      = 0.06f
    var humanPauseRate     = 0.04f
    var microDriftMaxPx    = 3.0f
    var overlayStealthMode = true
    var cooldownMs         = 200L
    var trackingActive     = true

    var tornadoEnabled    = true
    var tornadoSpeedMs    = 900
    var tornadoPauseMs    = 400L
    var tornadoRadius     = 140f

    var redMin    = 180
    var greenMax  = 90
    var blueMax   = 90
    var minPixels = 15
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/Humanizer.kt": """
package com.sys.helper

import kotlin.math.abs
import kotlin.math.sin
import kotlin.random.Random

object Humanizer {

    private var lastX = 0f
    private var lastY = 0f
    private var phase = 0.0
    private var streak = 0

    @Synchronized
    fun shouldMiss(): Boolean {
        streak++
        if (streak >= Random.nextInt(8, 15)) { streak = 0; return true }
        return Random.nextFloat() < Config.humanMissRate
    }

    @Synchronized
    fun shouldPause(): Boolean = Random.nextFloat() < Config.humanPauseRate

    @Synchronized
    fun humanize(targetX: Float, targetY: Float): Pair<Float, Float> {
        phase += 0.08
        val driftX = (sin(phase) * Config.microDriftMaxPx).toFloat()
        val driftY = (sin(phase * 1.37) * Config.microDriftMaxPx).toFloat()
        val rndX   = Random.nextFloat() * Config.jitterPx - Config.jitterPx / 2
        val rndY   = Random.nextFloat() * Config.jitterPx - Config.jitterPx / 2

        var nx = targetX + driftX + rndX
        var ny = targetY + driftY + rndY

        if (shouldMiss()) {
            nx += if (Random.nextBoolean()) 18f else -18f
            ny += if (Random.nextBoolean()) 10f else -10f
        }
        if (abs(nx - lastX) > 90f) nx = lastX + (nx - lastX) * 0.5f
        if (abs(ny - lastY) > 90f) ny = lastY + (ny - lastY) * 0.5f

        lastX = nx; lastY = ny
        return nx to ny
    }
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/AimController.kt": """
package com.sys.helper

object AimController {
    private var shotCounter = 0

    @Synchronized
    fun computeAim(cX: Float, cY: Float, tX: Float, tY: Float): Pair<Float, Float> {
        val dx = tX - cX; val dy = tY - cY
        if (dx * dx + dy * dy > Config.fovRadiusPx * Config.fovRadiusPx)
            return cX to cY

        shotCounter++
        val aimHead = (shotCounter % 10) < (Config.headshotRatio * 10).toInt()
        val offY = if (aimHead) -40f else -20f

        val f = 1f / Config.smoothing.coerceAtLeast(1)
        val nx = cX + dx * f
        val ny = cY + dy * f + offY * f
        return Humanizer.humanize(nx, ny)
    }
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/TouchInjector.kt": """
package com.sys.helper

import android.content.pm.PackageManager
import rikka.shizuku.Shizuku
import rikka.shizuku.ShizukuRemoteProcess
import java.util.Locale

object TouchInjector {

    private var process: ShizukuRemoteProcess? = null

    fun isReady(): Boolean =
        !Shizuku.isPreV11() &&
        Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED

    @Synchronized
    fun init(): Boolean {
        if (!isReady()) return false
        if (process != null) return true
        process = runCatching {
            Shizuku.newProcess(arrayOf("sh"), null, null)
        }.getOrNull()
        return process != null
    }

    private fun f(v: Float) = String.format(Locale.US, "%.1f", v)

    @Synchronized
    fun smoothSwipe(x1: Float, y1: Float, x2: Float, y2: Float,
                    durationMs: Int = Config.aimSpeedMs, steps: Int = 8) {
        val p = process ?: if (!init()) return else return
        val out = p.outputStream ?: return
        val sb = StringBuilder()
        sb.append("input motionevent DOWN ").append(f(x1)).append(' ').append(f(y1)).append('\\n')
        for (i in 1..steps) {
            val t = i.toFloat() / steps
            val e = 1f - (1f - t) * (1f - t)
            val x = x1 + (x2 - x1) * e
            val y = y1 + (y2 - y1) * e
            sb.append("input motionevent MOVE ").append(f(x)).append(' ').append(f(y)).append('\\n')
        }
        sb.append("input motionevent UP ").append(f(x2)).append(' ').append(f(y2)).append('\\n')
        runCatching { out.write(sb.toString().toByteArray()); out.flush() }
    }

    @Synchronized
    fun tornado(cx: Float, cy: Float,
                radius: Float = Config.tornadoRadius,
                totalMs: Int = Config.tornadoSpeedMs,
                steps: Int = 48) {
        val p = process ?: if (!init()) return else return
        val out = p.outputStream ?: return
        val sb = StringBuilder()
        val sleepMs = (totalMs.toFloat() / steps / 1000f).coerceAtLeast(0.008f)

        val sx = cx; val sy = cy - radius
        sb.append("input motionevent DOWN ").append(f(sx)).append(' ').append(f(sy)).append('\\n')

        for (i in 1..steps) {
            val angle = (i.toFloat() / steps) * (2 * Math.PI) - (Math.PI / 2)
            val x = cx + (Math.cos(angle) * radius).toFloat()
            val y = cy + (Math.sin(angle) * radius).toFloat()
            sb.append("input motionevent MOVE ").append(f(x)).append(' ').append(f(y)).append('\\n')
            sb.append("sleep ").append(String.format(Locale.US, "%.3f", sleepMs)).append('\\n')
        }
        sb.append("input motionevent UP ").append(f(sx)).append(' ').append(f(sy)).append('\\n')
        runCatching { out.write(sb.toString().toByteArray()); out.flush() }
    }

    @Synchronized
    fun release() { runCatching { process?.destroy() }; process = null }
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/ScreenCaptureService.kt": """
package com.sys.helper

import android.app.*
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.*
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.IBinder
import kotlin.concurrent.thread
import kotlin.math.abs

class ScreenCaptureService : Service() {

    @Volatile private var running = true
    private var imageReader: ImageReader? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var projection: MediaProjection? = null
    private var worker: Thread? = null
    private var tornadoThread: Thread? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val data = intent?.getParcelableExtra<Intent>("data") ?: return START_STICKY
        val mgr = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        projection = mgr.getMediaProjection(Activity.RESULT_OK, data)

        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(1, buildNotification(),
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
        } else startForeground(1, buildNotification())

        startCapture()
        startTornadoLoop()
        return START_STICKY
    }

    private fun buildNotification(): Notification {
        val ch = NotificationChannel("asis", "Servicio", NotificationManager.IMPORTANCE_MIN)
        (getSystemService(NOTIFICATION_SERVICE) as NotificationManager).createNotificationChannel(ch)
        return Notification.Builder(this, "asis")
            .setContentTitle("Servicio del Sistema")
            .setSmallIcon(android.R.drawable.ic_menu_view)
            .build()
    }

    private fun startCapture() {
        val dm = resources.displayMetrics
        val w = dm.widthPixels; val h = dm.heightPixels
        imageReader = ImageReader.newInstance(w, h, PixelFormat.RGBA_8888, 2)
        virtualDisplay = projection?.createVirtualDisplay(
            "cap", w, h, dm.densityDpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            imageReader!!.surface, null, null
        )
        worker = thread(name = "aim-loop") {
            var lastFire = 0L
            while (running) {
                val image = imageReader?.acquireLatestImage()
                if (image == null) { Thread.sleep(5); continue }
                try {
                    val bmp = Bitmap.createBitmap(image.width, image.height, Bitmap.Config.ARGB_8888)
                    bmp.copyPixelsFromBuffer(image.planes[0].buffer)
                    val now = System.currentTimeMillis()
                    if (Config.trackingActive && now - lastFire > Config.cooldownMs) {
                        detectEnemy(bmp)?.let { (ex, ey) ->
                            if (!Humanizer.shouldPause()) {
                                val cx = w / 2f; val cy = h / 2f
                                val (tx, ty) = AimController.computeAim(cx, cy, ex, ey)
                                if (abs(tx - cx) > 2f || abs(ty - cy) > 2f) {
                                    TouchInjector.smoothSwipe(cx, cy, tx, ty)
                                    lastFire = now
                                }
                            }
                        }
                    }
                    bmp.recycle()
                } catch (_: Throwable) {} finally { image.close() }
            }
        }
    }

    private fun startTornadoLoop() {
        tornadoThread = thread(name = "tornado-loop") {
            while (running) {
                if (Config.tornadoEnabled && Config.trackingActive) {
                    val dm = resources.displayMetrics
                    val cx = dm.widthPixels / 2f
                    val cy = dm.heightPixels / 2f
                    runCatching { TouchInjector.tornado(cx, cy) }
                    Thread.sleep(Config.tornadoPauseMs)
                } else Thread.sleep(500)
            }
        }
    }

    private fun detectEnemy(bmp: Bitmap): Pair<Float, Float>? {
        val w = bmp.width; val h = bmp.height
        val cx = w / 2; val cy = h / 2
        val r = Config.fovRadiusPx.toInt()
        var sx = 0L; var sy = 0L; var cnt = 0
        val row = IntArray(w)
        val y0 = (cy - r).coerceAtLeast(0); val y1 = (cy + r).coerceAtMost(h - 1)
        val x0 = (cx - r).coerceAtLeast(0); val x1 = (cx + r).coerceAtMost(w - 1)
        for (y in y0..y1) {
            bmp.getPixels(row, 0, w, 0, y, w, 1)
            for (x in x0..x1) {
                val p = row[x]
                if (Color.red(p) > Config.redMin &&
                    Color.green(p) < Config.greenMax &&
                    Color.blue(p) < Config.blueMax) { sx += x; sy += y; cnt++ }
            }
        }
        return if (cnt > Config.minPixels) (sx.toFloat() / cnt) to (sy.toFloat() / cnt) else null
    }

    override fun onDestroy() {
        running = false
        worker?.interrupt(); tornadoThread?.interrupt()
        virtualDisplay?.release(); imageReader?.close(); projection?.stop()
        super.onDestroy()
    }
    override fun onBind(intent: Intent?): IBinder? = null
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/OverlayService.kt": """
package com.sys.helper

import android.app.Service
import android.content.Intent
import android.graphics.*
import android.os.IBinder
import android.view.View
import android.view.WindowManager

class OverlayService : Service() {
    private var view: View? = null
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (view != null) return START_STICKY
        val wm = getSystemService(WINDOW_SERVICE) as WindowManager
        val v = object : View(this) {
            private val p = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.argb(if (Config.overlayStealthMode) 40 else 120, 0, 255, 0)
                style = Paint.Style.STROKE; strokeWidth = 3f
            }
            override fun onDraw(canvas: Canvas) {
                if (Config.overlayStealthMode) return
                canvas.drawCircle(width / 2f, height / 2f, Config.fovRadiusPx, p)
            }
        }
        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                or WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT)
        runCatching { wm.addView(v, params) }
        view = v
        return START_STICKY
    }
    override fun onDestroy() {
        view?.let { runCatching { (getSystemService(WINDOW_SERVICE) as WindowManager).removeView(it) } }
        view = null; super.onDestroy()
    }
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/java/com/sys/helper/MainActivity.kt": """
package com.sys.helper

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Button
import android.widget.Switch
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import rikka.shizuku.Shizuku

class MainActivity : AppCompatActivity() {

    private val captureLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()) { res ->
        if (res.resultCode == RESULT_OK) {
            val i = Intent(this, ScreenCaptureService::class.java).putExtra("data", res.data)
            ContextCompat.startForegroundService(this, i)
            Toast.makeText(this, "Servicio iniciado", Toast.LENGTH_SHORT).show()
        }
    }

    private val shizukuListener =
        Shizuku.OnRequestPermissionResultListener { _, grant ->
            if (grant == PackageManager.PERMISSION_GRANTED) TouchInjector.init()
        }

    override fun onCreate(s: Bundle?) {
        super.onCreate(s)
        setContentView(R.layout.activity_main)

        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:$packageName")))
        }
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 100)
        }

        Shizuku.addRequestPermissionResultListener(shizukuListener)
        if (!Shizuku.isPreV11() && Shizuku.checkSelfPermission() != PackageManager.PERMISSION_GRANTED) {
            runCatching { Shizuku.requestPermission(0) }
        } else TouchInjector.init()

        startService(Intent(this, OverlayService::class.java))

        val swTornado = findViewById<Switch>(R.id.swTornado)
        swTornado.isChecked = Config.tornadoEnabled
        swTornado.setOnCheckedChangeListener { _, v -> Config.tornadoEnabled = v }

        findViewById<Button>(R.id.btnStart).setOnClickListener {
            if (!TouchInjector.isReady()) {
                Toast.makeText(this, "Concede permiso a Shizuku", Toast.LENGTH_SHORT).show()
                runCatching { Shizuku.requestPermission(0) }
                return@setOnClickListener
            }
            TouchInjector.init()
            val mgr = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            captureLauncher.launch(mgr.createScreenCaptureIntent())
        }
    }

    override fun onDestroy() {
        Shizuku.removeRequestPermissionResultListener(shizukuListener)
        super.onDestroy()
    }
}
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/res/layout/activity_main.xml": """
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:orientation="vertical"
    android:padding="24dp"
    android:gravity="center"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <TextView
        android:text="Servicio del Sistema"
        android:textSize="22sp"
        android:layout_marginBottom="24dp"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"/>

    <Switch
        android:id="@+id/swTornado"
        android:text="Movimiento Tornado"
        android:layout_marginBottom="16dp"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"/>

    <Button
        android:id="@+id/btnStart"
        android:text="Iniciar"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"/>
</LinearLayout>
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/res/values/strings.xml": """
<resources>
    <string name="app_name">Servicio del Sistema</string>
</resources>
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/res/values/colors.xml": """
<resources>
    <color name="purple_200">#FFBB86FC</color>
    <color name="black">#FF000000</color>
    <color name="white">#FFFFFFFF</color>
</resources>
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/res/values/themes.xml": """
<resources>
    <style name="Theme.AimFF" parent="Theme.AppCompat.Light.NoActionBar"/>
</resources>
""",

# ══════════════════════════════════════════════════════════════
"app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml": """
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/purple_200"/>
    <foreground android:drawable="@color/white"/>
</adaptive-icon>
""",

# ══════════════════════════════════════════════════════════════
# ⚠️ ARCHIVO OCULTO: workflow de GitHub Actions
".github/workflows/build.yml": """
name: Build APK

on: [push, workflow_dispatch]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: 'temurin'
          java-version: '17'
      - name: Descargar gradle-wrapper.jar
        run: |
          mkdir -p gradle/wrapper
          curl -sL -o gradle/wrapper/gradle-wrapper.jar \\
            https://github.com/gradle/gradle/raw/v8.7.0/gradle/wrapper/gradle-wrapper.jar
      - name: Dar permisos a gradlew
        run: |
          if [ -f ./gradlew ]; then chmod +x ./gradlew; fi
      - name: Generar gradlew
        run: |
          if [ ! -f ./gradlew ]; then
            gradle wrapper --gradle-version 8.7
            chmod +x ./gradlew
          fi
        continue-on-error: true
      - name: Build APK
        run: ./gradlew assembleDebug --no-daemon --stacktrace
      - uses: actions/upload-artifact@v4
        with:
          name: AimFF-APK
          path: app/build/outputs/apk/debug/*.apk
""",

# ══════════════════════════════════════════════════════════════
# README con instrucciones dentro del proyecto
"README.md": """
# AimFF — Servicio del Sistema

App Android de asistencia de puntería con Shizuku.

## Cómo compilar (GitHub Actions)

1. Sube TODA esta carpeta a un repositorio de GitHub.
2. Ve a la pestaña **Actions** → se compila sola.
3. Descarga el APK desde **Artifacts → AimFF-APK**.

## Cómo instalar

1. Instala **Shizuku** desde Play Store.
2. Activa **Depuración inalámbrica** en Opciones de desarrollador.
3. Dentro de Shizuku → "Emparejar" → usa depuración inalámbrica.
4. Instala el APK de AimFF.
5. Abre AimFF → concede **overlay** + **Shizuku** + **captura**.
6. Pulsa **Iniciar**.

## Ajustes

Todo en `Config.kt`:
- `tornadoSpeedMs` → 900 (más bajo = más rápido)
- `fovRadiusPx` → 220
- `smoothing` → 10 (más bajo = más pegada)
- `redMin/greenMax/blueMax` → colores del enemigo
"""
}

def build():
    for path, content in FILES.items():
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(textwrap.dedent(content).lstrip("\n"))
    with zipfile.ZipFile("AimFF.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in os.walk(ROOT):
            for fn in fs:
                fp = os.path.join(dp, fn)
                z.write(fp, os.path.relpath(fp, "."))
    print("=" * 60)
    print("✅ TODO LISTO")
    print("=" * 60)
    print("📁 Carpeta generada:", os.path.abspath(ROOT))
    print("📦 ZIP generado:     ", os.path.abspath("AimFF.zip"))
    print("")
    print("👉 SIGUIENTE PASO:")
    print("   1. Ve a github.com/new → crea repo 'AimFF'")
    print("   2. Arrastra TODA la carpeta AimFF/ al repo")
    print("   3. Pestaña Actions → espera → descarga APK")
    print("=" * 60)

if __name__ == "__main__":
    build()
