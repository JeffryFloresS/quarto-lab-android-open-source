package dev.jeffry.quartolab

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.core.content.pm.PackageInfoCompat
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.withContext
import org.json.JSONObject
import javax.net.ssl.HttpsURLConnection
import java.net.URL

object PortalUpdates {
    const val PORTAL = "https://estadigrafa-ucr.onrender.com/"
    const val DOWNLOAD = PORTAL + "apk/"
    const val LABS = PORTAL + "recursos/"
    private const val MANIFEST = DOWNLOAD + "version.json"
    data class Result(val message: String, val available: Boolean = false)
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("portal_updates", Context.MODE_PRIVATE)
    fun autoCheck(ctx: Context) = prefs(ctx).getBoolean("automatic", false)
    fun setAutoCheck(ctx: Context, value: Boolean) { prefs(ctx).edit().putBoolean("automatic", value).apply() }
    fun open(ctx: Context, url: String) {
        if (url !in listOf(PORTAL, DOWNLOAD, LABS)) return
        runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
            .onFailure { Toast.makeText(ctx, "No hay navegador disponible.", Toast.LENGTH_SHORT).show() }
    }
    val packages = listOf(
        "Python · numpy · Incluido", "Python · pandas · Incluido", "Python · scipy · Incluido",
        "Python · matplotlib · Incluido", "Python · statsmodels · Incluido",
        "Python · scikit-learn · No verificado", "Python · seaborn · No verificado",
        "Python · torch · No verificado",
        "R · ggplot2 · Incluido", "R · dplyr · Incluido", "R · tidyr · Incluido",
        "R · readr · Incluido", "R · tibble · Incluido", "R · MASS · Incluido",
        "R · Matrix · Incluido", "R · lme4 · Incluido", "R · psych · Incluido",
        "R · lavaan · Incluido", "R · data.table · No verificado", "R · brms · No verificado"
    )
    suspend fun check(ctx: Context): Result = withContext(Dispatchers.IO) {
        try {
            val conn = URL(MANIFEST).openConnection() as HttpsURLConnection
            val root = try {
                conn.instanceFollowRedirects = false
                conn.connectTimeout = 8000
                conn.readTimeout = 12000
                conn.setRequestProperty("Accept", "application/json")
                conn.useCaches = false
                if (conn.responseCode != 200) error("HTTP")
                val bytes = conn.inputStream.use { input ->
                    val out = java.io.ByteArrayOutputStream()
                    val buffer = ByteArray(2048)
                    while (true) {
                        val count = input.read(buffer)
                        if (count == -1) break
                        if (out.size() + count > 32768) error("Manifiesto mayor al límite")
                        out.write(buffer, 0, count)
                    }
                    out.toByteArray()
                }
                JSONObject(bytes.toString(Charsets.UTF_8))
            } finally { conn.disconnect() }
            if (root.getInt("schema") != 1) error("Formato desconocido")
            val stable = root.optJSONObject("stable")
            if (stable == null) {
                Result("La edición integrada aún no tiene descarga estable. Consulta la página de descargas.")
            } else if (stable.optString("packageId") != ctx.packageName) {
                Result("Hay otra edición de Quarto Lab. No es una actualización de esta instalación.")
            } else {
                val installed = PackageInfoCompat.getLongVersionCode(ctx.packageManager.getPackageInfo(ctx.packageName, 0))
                val latest = stable.getLong("versionCode")
                if (latest > installed) Result("Nueva versión disponible. Abre Ajustes → Descargas de Quarto Lab.", true)
                else Result("No hay una versión estable más reciente para esta edición.")
            }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { Result("No se pudo consultar la versión. Puedes seguir trabajando sin Internet.") }
    }
}
