package dev.jeffry.quartolab.data

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import java.io.File

/** Archivos locales de la app. Todo vive en el almacenamiento interno (sin red). */
object Storage {
    lateinit var notebooksDir: File; private set
    /** Carpeta compartida por Python (cwd) y R (setwd): datos CSV/XLSX/RDS. */
    lateinit var dataDir: File; private set
    lateinit var configDir: File; private set
    lateinit var cacheDir: File; private set

    fun init(ctx: Context) {
        notebooksDir = File(ctx.filesDir, "notebooks").apply { mkdirs() }
        dataDir = File(ctx.filesDir, "datos").apply { mkdirs() }
        configDir = File(ctx.filesDir, "config").apply { mkdirs() }
        cacheDir = ctx.cacheDir
        if (notebooksDir.listFiles().isNullOrEmpty()) {
            ctx.assets.open("examples/bienvenida.qmd").use { inp ->
                File(notebooksDir, "bienvenida.qmd").outputStream().use { inp.copyTo(it) }
            }
        }
        // Ejemplos nuevos: se copian una sola vez (también en instalaciones existentes)
        val marca = File(configDir, ".ejemplo-matematicas")
        if (!marca.exists()) {
            val destino = File(notebooksDir, "matematicas.qmd")
            if (!destino.exists()) runCatching {
                ctx.assets.open("examples/matematicas.qmd").use { inp -> destino.outputStream().use { inp.copyTo(it) } }
            }
            marca.writeText("1")
        }
        val prueba = File(configDir, ".ejemplo-prueba-307")
        if (!prueba.exists()) {
            val destino = File(notebooksDir, "prueba-integrada-307.qmd")
            if (!destino.exists()) ctx.assets.open("examples/prueba-integrada-307.qmd").use { inp -> destino.outputStream().use { inp.copyTo(it) } }
            prueba.writeText("1")
        }
        val paquetes = File(configDir, ".ejemplo-paquetes-curados")
        if (!paquetes.exists()) {
            runCatching {
                ensurePackageLab(ctx)
                paquetes.writeText("1")
            }
        }
    }

    /** Recupera la práctica bajo demanda sin sobrescribir un cuaderno editado. */
    @Synchronized
    fun ensurePackageLab(ctx: Context): File {
        val destino = File(notebooksDir, "paquetes-curados.qmd")
        if (destino.isFile) return destino
        val temp = File.createTempFile("laboratorio-", ".tmp", notebooksDir)
        try {
            ctx.assets.open("examples/paquetes-curados.qmd").use { input ->
                temp.outputStream().use { input.copyTo(it) }
            }
            require(temp.length() > 0) { "Recurso de prueba vacío" }
            try {
                java.nio.file.Files.move(temp.toPath(), destino.toPath())
            } catch (e: java.nio.file.FileAlreadyExistsException) {
                if (!destino.isFile) throw e
            }
            return destino
        } finally {
            temp.delete()
        }
    }

    fun listNotebooks(): List<File> = notebooksDir.listFiles { f ->
        f.isFile && (f.name.endsWith(".qmd", true) || f.name.endsWith(".ipynb", true))
    }?.sortedByDescending { it.lastModified() } ?: emptyList()

    fun listData(): List<File> = dataDir.listFiles { f -> f.isFile }?.sortedBy { it.name } ?: emptyList()

    fun notebook(name: String) = File(notebooksDir, safeName(name))

    fun uniqueName(base: String, ext: String, dir: File = notebooksDir): String {
        var n = "$base.$ext"; var i = 2
        while (File(dir, n).exists()) { n = "$base-$i.$ext"; i++ }
        return n
    }

    fun safeName(name: String) = name.replace(Regex("[\\\\/:*?\"<>|]"), "_").trim().ifEmpty { "cuaderno.qmd" }

    fun displayName(ctx: Context, uri: Uri): String {
        ctx.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
            if (c.moveToFirst()) return c.getString(0)
        }
        return uri.lastPathSegment?.substringAfterLast('/') ?: "archivo"
    }

    /** Copia un archivo elegido por el usuario (SAF) a una carpeta interna. */
    fun importUri(ctx: Context, uri: Uri, dir: File): File {
        val raw = safeName(displayName(ctx, uri))
        val base = raw.substringBeforeLast('.', raw)
        val ext = raw.substringAfterLast('.', "")
        val name = if (File(dir, raw).exists()) uniqueName(base, ext, dir) else raw
        val dst = File(dir, name)
        ctx.contentResolver.openInputStream(uri)!!.use { inp -> dst.outputStream().use { inp.copyTo(it) } }
        return dst
    }

    /**
     * Importa un cuaderno decidiendo el formato por el contenido, no solo por el nombre
     * (Drive/Colab entregan archivos como "Markdown Guide" sin extensión o "x.ipynb.json").
     */
    fun importNotebook(ctx: Context, uri: Uri): File {
        val f = importUri(ctx, uri, notebooksDir)
        val head = f.inputStream().use { inp -> ByteArray(4096).let { b -> String(b, 0, maxOf(0, inp.read(b))) } }
        val t = head.trimStart('\uFEFF', ' ', '\n', '\r', '\t')
        val isJson = t.startsWith("{") && (head.contains("\"cells\"") || head.contains("\"nbformat\""))
        val stem = f.name.replace(Regex("(?i)(\\.ipynb)?\\.json$"), "").replace(Regex("(?i)\\.(qmd|ipynb|md|txt)$"), "")
        val wanted = when {
            isJson -> "ipynb"
            f.name.endsWith(".qmd", true) -> return f
            else -> "qmd"
        }
        if (f.name.equals("$stem.$wanted", true)) return f
        val target = if (File(notebooksDir, "$stem.$wanted").exists()) File(notebooksDir, uniqueName(stem, wanted, notebooksDir)) else File(notebooksDir, "$stem.$wanted")
        return if (f.renameTo(target)) target else f
    }

    fun writeToUri(ctx: Context, uri: Uri, bytes: ByteArray) {
        ctx.contentResolver.openOutputStream(uri, "wt")!!.use { it.write(bytes) }
    }
}
