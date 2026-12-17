package pe.prototipo.movilbuscador

import android.content.Context
import android.media.AudioAttributes
import android.os.Build
import android.os.VibrationAttributes
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CANAL_VIBRACION)
            .setMethodCallHandler { llamada, resultado ->
                if (llamada.method != "vibrar") {
                    resultado.notImplemented()
                    return@setMethodCallHandler
                }
                try {
                    vibrarAviso()
                    resultado.success(null)
                } catch (error: RuntimeException) {
                    // Sin registrar nada: la app ignora el error y el aviso se ve igual.
                    resultado.error("VIBRACION_NO_DISPONIBLE", null, null)
                }
            }
    }

    /**
     * Una vibracion corta con uso de notificacion (CONTRATO-HU-12, 4 bis): Android decide si vibra
     * segun los ajustes del usuario. La app no los lee, no los cambia y no los salta.
     */
    @Suppress("DEPRECATION") // Las variantes anteriores a Android 13 siguen haciendo falta (minSdk 24).
    private fun vibrarAviso() {
        val vibrador: Vibrator? =
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                getSystemService(VibratorManager::class.java)?.defaultVibrator
            } else {
                getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
            }
        if (vibrador == null) return

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            vibrador.vibrate(
                VibrationEffect.createOneShot(DURACION_MS, VibrationEffect.DEFAULT_AMPLITUDE),
                VibrationAttributes.createForUsage(VibrationAttributes.USAGE_NOTIFICATION),
            )
            return
        }

        val notificacion = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            vibrador.vibrate(
                VibrationEffect.createOneShot(DURACION_MS, VibrationEffect.DEFAULT_AMPLITUDE),
                notificacion,
            )
        } else {
            vibrador.vibrate(DURACION_MS, notificacion)
        }
    }

    private companion object {
        const val CANAL_VIBRACION = "pe.prototipo.movilbuscador/vibracion"
        const val DURACION_MS = 250L
    }
}
