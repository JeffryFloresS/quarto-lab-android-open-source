package dev.jeffry.quartolab.web

import android.content.Context
import dev.jeffry.quartolab.data.RPackageStore
import android.webkit.WebResourceResponse
import androidx.webkit.WebViewAssetLoader
import java.io.IOException

/**
 * Sirve assets/web/ en https://appassets.androidplatform.net/ con los MIME correctos
 * (.wasm, .mjs) para que webR y el editor carguen sin red y sin file://.
 */
class AssetServer(private val ctx: Context) : WebViewAssetLoader.PathHandler {
    override fun handle(path: String): WebResourceResponse? {
        val clean = path.substringBefore('?').trimStart('/').ifEmpty { "app/index.html" }
        if (clean.contains("..")) return null
        return try {
            val stream = RPackageStore.open(ctx, clean) ?: ctx.assets.open("web/$clean")
            WebResourceResponse(mime(clean), if (isText(clean)) "utf-8" else null, stream).apply {
                responseHeaders = mapOf(
                    "Access-Control-Allow-Origin" to "*",
                    "Cache-Control" to "no-cache",
                )
            }
        } catch (_: IOException) {
            WebResourceResponse("text/plain", "utf-8", 404, "Not Found", emptyMap(), null)
        }
    }

    private fun isText(p: String) = mime(p).let { it.startsWith("text/") || it.endsWith("javascript") || it.endsWith("json") }

    private fun mime(p: String): String = when (p.substringAfterLast('.').lowercase()) {
        "html" -> "text/html"
        "js", "mjs" -> "text/javascript"
        "css" -> "text/css"
        "json", "metadata" -> "application/json"
        "wasm" -> "application/wasm"
        "svg" -> "image/svg+xml"
        "png" -> "image/png"
        "woff2" -> "font/woff2"
        "woff" -> "font/woff"
        "ttf" -> "font/ttf"
        "tgz", "gz" -> "application/gzip"
        else -> if (p.endsWith("PACKAGES")) "text/plain" else "application/octet-stream"
    }
}
