package dev.jeffry.quartolab.web

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.util.Base64
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.widget.Toast
import dev.jeffry.quartolab.data.Config
import dev.jeffry.quartolab.data.Storage
import dev.jeffry.quartolab.python.PythonKernel
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/**
 * Puente local JS <-> Kotlin (sin red). El JS llama `QLabAndroid.call(id, metodo, argsJson)`
 * y Kotlin responde con `window.__qlabResolve(id, jsonString)`.
 */
class QLabBridge(
    private val ctx: Context,
    private val webView: WebView,
    private val scope: CoroutineScope,
    private val notebookName: String,
    private val onBack: () -> Unit,
    private val onExport: (name: String, mime: String, bytes: ByteArray, done: (Boolean) -> Unit) -> Unit,
) {
    private val main = Handler(Looper.getMainLooper())
    private val maxExchangeBytes = 25L * 1024 * 1024

    @JavascriptInterface
    fun call(id: String, method: String, argsJson: String) {
        val args = JSONArray(argsJson)
        scope.launch(Dispatchers.IO) {
            val result: Any = try {
                dispatch(method, args)
            } catch (e: Throwable) {
                JSONObject().put("error", e.toString())
            }
            resolve(id, result.toString())
        }
    }

    private suspend fun dispatch(method: String, a: JSONArray): Any = when (method) {
        "getContext" -> {
            val f = Storage.notebook(notebookName)
            JSONObject()
                .put("name", notebookName)
                .put("text", if (f.exists()) f.readText() else JSONObject.NULL)
                .put("theme", JSONObject(Config.theme(ctx).toString()))
                .put("themes", JSONObject(Config.themesJson(ctx)).getJSONArray("themes"))
                .put("snippets", JSONObject(Config.snippetsJson(ctx)))
                .put("fontScale", Config.fontScale(ctx).toDouble())
        }
        "saveNotebook" -> {
            val f = Storage.notebook(a.getString(0))
            val tmp = File(f.parentFile, f.name + ".tmp")
            tmp.writeText(a.getString(1)); tmp.renameTo(f) // escritura atómica
            ok()
        }
        "runPython" -> JSONObject(PythonKernel.run(a.getString(0)))
        "resetPython" -> JSONObject(PythonKernel.reset())
        "listExchange" -> JSONObject().apply {
            Storage.listData().filter { it.length() <= maxExchangeBytes }.forEach {
                put(it.name, Base64.encodeToString(it.readBytes(), Base64.NO_WRAP))
            }
        }
        "writeExchange" -> {
            File(Storage.dataDir, Storage.safeName(a.getString(0))).writeBytes(Base64.decode(a.getString(1), Base64.DEFAULT))
            ok()
        }
        "exportFile" -> {
            val bytes = a.getString(1).toByteArray()
            val done = kotlinx.coroutines.CompletableDeferred<Boolean>()
            main.post { onExport(a.getString(0), a.getString(2), bytes) { done.complete(it) } }
            JSONObject().put("ok", done.await())
        }
        "toast" -> { main.post { Toast.makeText(ctx, a.getString(0), Toast.LENGTH_SHORT).show() }; ok() }
        "back" -> { main.post(onBack); ok() }
        else -> throw IllegalArgumentException("Método desconocido: $method")
    }

    private fun ok() = JSONObject().put("ok", true)

    private fun resolve(id: String, json: String) {
        val js = "window.__qlabResolve(${JSONObject.quote(id)}, ${JSONObject.quote(json)})"
        main.post { webView.evaluateJavascript(js, null) }
    }
}
