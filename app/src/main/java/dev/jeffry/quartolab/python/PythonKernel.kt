package dev.jeffry.quartolab.python

import android.content.Context
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import dev.jeffry.quartolab.data.Storage
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.withContext
import java.io.File
import java.util.concurrent.Executors

/**
 * Kernel Python embebido (Chaquopy). Un único hilo dedicado ejecuta todas las celdas
 * en orden, con un espacio de nombres persistente (ver python/qlab_kernel.py).
 */
object PythonKernel {
    private val thread = Executors.newSingleThreadExecutor { r -> Thread(null, r, "qlab-python", 64L * 1024 * 1024) }
    private val dispatcher = thread.asCoroutineDispatcher()
    private var module: PyObject? = null
    private var packageModule: PyObject? = null
    private val ready = CompletableDeferred<String>()

    fun warmUp(ctx: Context) {
        thread.execute {
            runCatching {
                val m = Python.getInstance().getModule("qlab_kernel")
                val info = m.callAttr("setup", Storage.dataDir.absolutePath, File(ctx.cacheDir, "mpl").absolutePath).toString()
                module = m
                runCatching {
                    val packages = Python.getInstance().getModule("qlab_packages")
                    packages.callAttr("setup", File(ctx.filesDir, "python-packages").absolutePath)
                    packageModule = packages
                }
                // Precarga NumPy en segundo plano (pandas/matplotlib se importan al usarse).
                m.callAttr("run", "import numpy")
                info
            }.onSuccess { ready.complete(it) }.onFailure { ready.completeExceptionally(it) }
        }
    }

    suspend fun run(code: String): String {
        ready.await()
        return withContext(dispatcher) {
            runCatching { module!!.callAttr("run", code).toString() }
                .getOrElse { e -> """{"outputs":[{"type":"error","text":${org.json.JSONObject.quote(e.toString())}}]}""" }
        }
    }

    suspend fun packageStatus(): String {
        ready.await()
        return withContext(dispatcher) { packageModule?.callAttr("status")?.toString() ?: "{}" }
    }

    suspend fun installPackage(name: String): String {
        ready.await()
        return withContext(dispatcher) {
            packageModule?.callAttr("install", name)?.toString()
                ?: """{"ok":false,"message":"Gestor no disponible."}"""
        }
    }

    suspend fun reset(): String {
        ready.await()
        return withContext(dispatcher) { module!!.callAttr("reset").toString() }
    }
}
