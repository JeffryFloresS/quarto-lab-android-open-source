package dev.jeffry.quartolab.ui

import android.annotation.SuppressLint
import android.content.Intent
import android.net.Uri
import java.net.URI
import android.webkit.ConsoleMessage
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.systemBarsPadding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.webkit.WebViewAssetLoader
import dev.jeffry.quartolab.data.Storage
import dev.jeffry.quartolab.web.AssetServer
import dev.jeffry.quartolab.web.QLabBridge

private class PendingExport(val bytes: ByteArray, val done: (Boolean) -> Unit)

/** Pantalla del cuaderno: un único WebView local con el editor (CodeMirror + markdown-it + KaTeX + webR). */
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun NotebookScreen(name: String, onBack: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val pending = remember { arrayOfNulls<PendingExport>(1) }
    val exporter = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("*/*")) { uri: Uri? ->
        val p = pending[0] ?: return@rememberLauncherForActivityResult
        pending[0] = null
        if (uri == null) { p.done(false); return@rememberLauncherForActivityResult }
        runCatching { Storage.writeToUri(ctx, uri, p.bytes) }
            .onSuccess { Toast.makeText(ctx, "Exportado", Toast.LENGTH_SHORT).show(); p.done(true) }
            .onFailure { Toast.makeText(ctx, "Error: ${it.message}", Toast.LENGTH_LONG).show(); p.done(false) }
    }

    val webView = remember {
        WebView(ctx).apply {
            val loader = WebViewAssetLoader.Builder().addPathHandler("/", AssetServer(ctx)).build()
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.builtInZoomControls = true
            settings.displayZoomControls = false
            settings.textZoom = 100
            settings.setSupportMultipleWindows(false)
            webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? {
                    // Todo se sirve desde el APK. Cualquier otro host queda bloqueado (100% offline).
                    if (request.url.scheme == "https" && request.url.host == "appassets.androidplatform.net" && request.url.port == -1) {
                        loader.shouldInterceptRequest(request.url)?.let { return it }
                    }
                    return WebResourceResponse("text/plain", "utf-8", 403, "Offline", emptyMap(), null)
                }
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    // Las referencias internas (notas al pie) pueden desplazarse en el mismo documento.
                    val current = view.url?.let { Uri.parse(it) }
                    if (request.isForMainFrame && request.url.fragment != null &&
                        current != null && request.url.buildUpon().fragment(null).build() ==
                        current.buildUpon().fragment(null).build()) return false

                    // Solo una navegación principal activada por el usuario puede salir del editor.
                    // Nunca cargar páginas remotas en el WebView que posee el puente nativo.
                    if (request.isForMainFrame && request.hasGesture() && request.method == "GET") {
                        val url = runCatching { URI(request.url.toString()) }.getOrNull()
                        if (url != null && url.scheme.equals("https", ignoreCase = true) &&
                            !url.host.isNullOrBlank() && !url.host.equals("appassets.androidplatform.net", ignoreCase = true) &&
                            url.rawUserInfo == null && (url.port == -1 || url.port == 443)) {
                            runCatching {
                                ctx.startActivity(Intent(Intent.ACTION_VIEW, request.url).apply {
                                    addCategory(Intent.CATEGORY_BROWSABLE)
                                })
                            }.onFailure {
                                Toast.makeText(ctx, "No se encontró una aplicación para abrir el enlace.", Toast.LENGTH_LONG).show()
                            }
                        } else {
                            Toast.makeText(ctx, "Solo se permiten enlaces externos HTTPS válidos.", Toast.LENGTH_SHORT).show()
                        }
                    }
                    return true
                }
            }
            webChromeClient = object : WebChromeClient() {
                override fun onConsoleMessage(m: ConsoleMessage): Boolean {
                    android.util.Log.d("QLabWeb", "${m.messageLevel()}: ${m.message()} (${m.sourceId()}:${m.lineNumber()})")
                    return true
                }
            }
            addJavascriptInterface(
                QLabBridge(ctx, this, scope, name, onBack) { fileName, _, bytes, done ->
                    pending[0] = PendingExport(bytes, done)
                    exporter.launch(fileName)
                },
                "QLabAndroid",
            )
            loadUrl("https://appassets.androidplatform.net/app/index.html")
        }
    }

    // Autoguardado al salir/pausar.
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle) {
        val obs = LifecycleEventObserver { _, e ->
            if (e == Lifecycle.Event.ON_PAUSE) webView.evaluateJavascript("window.qlabSave && window.qlabSave()", null)
        }
        lifecycle.addObserver(obs)
        onDispose {
            lifecycle.removeObserver(obs)
            webView.evaluateJavascript("window.qlabSave && window.qlabSave()", null)
            webView.postDelayed({ webView.destroy() }, 800)
        }
    }

    BackHandler { webView.evaluateJavascript("document.getElementById('back').click()", null) }

    AndroidView(factory = { webView }, modifier = Modifier.fillMaxSize().systemBarsPadding().imePadding())
}
