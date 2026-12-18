package dev.jeffry.quartolab.data

import android.content.Context
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.File
import java.io.InputStream
import java.net.URL
import javax.net.ssl.HttpsURLConnection
import java.security.MessageDigest

/** Repositorio adicional R local. El editor nunca recibe una URL externa de descarga. */
object RPackageStore {
    private const val PREFIX = "webr-repo/bin/emscripten/contrib/4.6/"
    private const val REMOTE = "https://repo.r-wasm.org/bin/emscripten/contrib/4.6/"
    private val lock = Mutex()
    data class Entry(val name: String, val version: String, val size: Long, val sha256: String,
                     val index: String, val description: String, val example: String) {
        val filename get() = "${name}_${version}.tgz"
    }
    data class Result(val ok: Boolean, val message: String)

    fun entries(ctx: Context): List<Entry> = runCatching {
        val catalog = JSONObject(ctx.assets.open("r-packages-curated.json").bufferedReader().use { it.readText() })
        val version = ctx.assets.open("web/webr/VERSION").bufferedReader().use { it.readText().trim() }
        require(catalog.getString("rSeries") == "4.6" && version == catalog.getString("webR") + "-android1")
        val items = catalog.getJSONArray("packages")
        (0 until items.length()).map { i ->
            val p = items.getJSONObject(i)
            Entry(p.getString("name"), p.getString("version"), p.getLong("size"),
                p.getString("sha256"), p.getString("index"), p.getString("description"), p.getString("example"))
        }.onEach {
            require(it.name.matches(Regex("[A-Za-z][A-Za-z0-9.]*")) && it.version.matches(Regex("[0-9][0-9.-]*")))
            require(it.sha256.matches(Regex("[0-9a-f]{64}")) && it.size in 1L..(4L * 1024 * 1024))
        }
    }.getOrDefault(emptyList())

    private fun directory(ctx: Context) = File(ctx.filesDir, "r-packages-4.6").apply { mkdirs() }
    private fun sha(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buf = ByteArray(65536)
            while (true) {
                val n = input.read(buf)
                if (n < 0) break
                digest.update(buf, 0, n)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it.toInt() and 0xff) }
    }
    private fun verified(file: File, entry: Entry): Boolean =
        runCatching { file.isFile && file.length() == entry.size && sha(file) == entry.sha256 }.getOrDefault(false)

    suspend fun downloaded(ctx: Context): Set<String> = withContext(Dispatchers.IO) {
        entries(ctx).filter { verified(File(directory(ctx), it.filename), it) }.map { it.name }.toSet()
    }

    suspend fun download(ctx: Context, name: String): Result = withContext(Dispatchers.IO) {
        lock.withLock {
            val entry = entries(ctx).firstOrNull { it.name == name }
                ?: return@withLock Result(false, "Paquete R no aprobado para esta compilación.")
            val folder = directory(ctx)
            val target = File(folder, entry.filename)
            if (verified(target, entry)) return@withLock Result(true, "Paquete R ya descargado.")
            val tmp = File.createTempFile("r-package-", ".tmp", folder)
            try {
                val connection = URL(REMOTE + entry.filename).openConnection() as HttpsURLConnection
                try {
                    connection.instanceFollowRedirects = false
                    connection.connectTimeout = 10000
                    connection.readTimeout = 15000
                    connection.useCaches = false
                    require(connection.responseCode == 200)
                    val deadline = System.nanoTime() + 45_000_000_000L
                    connection.inputStream.use { input ->
                        tmp.outputStream().use { out ->
                            val buf = ByteArray(32768)
                            var total = 0L
                            while (true) {
                                val count = input.read(buf)
                                if (count < 0) break
                                total += count
                                require(total <= entry.size && System.nanoTime() < deadline)
                                out.write(buf, 0, count)
                            }
                        }
                    }
                } finally { connection.disconnect() }
                require(verified(tmp, entry))
                // El temporal se encuentra en el mismo volumen privado; no publicar datos parciales.
                java.nio.file.Files.move(tmp.toPath(), target.toPath(),
                    java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                    java.nio.file.StandardCopyOption.ATOMIC_MOVE)
                Result(true, "${entry.name} descargado y verificado. Reabre el cuaderno R y ejecuta library(${entry.name}).")
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) { Result(false, "No se descargó el paquete: comprueba la conexión o la integridad del archivo.") }
            finally { tmp.delete() }
        }
    }

    /** Solo responde para el índice combinado o los nombres aprobados, no sirve otros archivos privados. */
    fun open(ctx: Context, clean: String): InputStream? {
        if (!clean.startsWith(PREFIX)) return null
        val name = clean.removePrefix(PREFIX)
        val catalog = entries(ctx)
        if (catalog.isEmpty()) return null
        if (name == "PACKAGES") {
            val extras = catalog.filter { verified(File(directory(ctx), it.filename), it) }
            if (extras.isEmpty()) return null
            val original = ctx.assets.open("web/" + PREFIX + "PACKAGES").bufferedReader().use { it.readText() }
            // Si una futura compilación ya incluye el paquete, el índice original tiene prioridad.
            val existing = original.lineSequence().filter { it.startsWith("Package: ") }
                .map { it.removePrefix("Package: ").trim() }.toSet()
            val blocks = extras.filter { it.name !in existing }.map { it.index }
            return ByteArrayInputStream((original.trimEnd() + "\n\n" + blocks.joinToString("\n\n") + "\n").toByteArray(Charsets.UTF_8))
        }
        val entry = catalog.firstOrNull { it.filename == name } ?: return null
        val file = File(directory(ctx), entry.filename)
        return if (verified(file, entry)) file.inputStream() else null
    }
}
