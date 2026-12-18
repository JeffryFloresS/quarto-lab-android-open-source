package dev.jeffry.quartolab.data

import android.content.Context
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.encodeToString
import java.io.File

val QJson = Json { ignoreUnknownKeys = true; prettyPrint = true; encodeDefaults = true }

@Serializable
data class Snippet(
    val id: String,
    val engine: String,          // python | r | markdown | any
    val category: String = "General",
    val title: String,
    val trigger: String = "",
    val body: String,
)

@Serializable
data class SnippetFile(val schemaVersion: Int = 1, val snippets: List<Snippet>)

/**
 * Temas y snippets: los valores por defecto vienen en assets/config/ (themes.json, snippets.json);
 * las personalizaciones del usuario se guardan en filesDir/config/ (themes.json, snippets.json).
 * Todo es JSON plano y determinista (sin sugerencias por IA).
 */
object Config {
    private const val PREFS = "qlab"
    private fun prefs(ctx: Context) = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    private fun userThemesFile() = File(Storage.configDir, "themes.json")
    private fun userSnippetsFile() = File(Storage.configDir, "snippets.json")

    private fun asset(ctx: Context, path: String) = ctx.assets.open(path).bufferedReader().use { it.readText() }

    // ---------- Temas ----------
    /** Lista de temas como JSON crudo (el mismo objeto lo consume el WebView). */
    fun themes(ctx: Context): List<JsonObject> {
        val base = QJson.parseToJsonElement(asset(ctx, "config/themes.json")).jsonObject["themes"] as JsonArray
        val user = userThemesFile().takeIf { it.exists() }?.let {
            runCatching { (QJson.parseToJsonElement(it.readText()).jsonObject["themes"] as JsonArray) }.getOrNull()
        } ?: JsonArray(emptyList())
        val all = LinkedHashMap<String, JsonObject>()
        (base + user).forEach { el -> val o = el.jsonObject; all[o["id"]!!.jsonPrimitive.content] = o }
        return all.values.toList()
    }

    fun selectedThemeId(ctx: Context): String = prefs(ctx).getString("theme", "ucr-dark")!!
    fun setTheme(ctx: Context, id: String) = prefs(ctx).edit().putString("theme", id).apply()
    fun theme(ctx: Context): JsonObject = themes(ctx).let { list ->
        list.firstOrNull { it["id"]!!.jsonPrimitive.content == selectedThemeId(ctx) } ?: list.first()
    }

    fun fontScale(ctx: Context): Float = prefs(ctx).getFloat("fontScale", 1f)
    fun setFontScale(ctx: Context, v: Float) = prefs(ctx).edit().putFloat("fontScale", v).apply()

    /** Agrega/reemplaza temas a partir de un JSON {"themes":[...]} o de un tema suelto. */
    fun importThemes(ctx: Context, text: String): Int {
        val el = QJson.parseToJsonElement(text).jsonObject
        val incoming = (el["themes"] as? JsonArray)?.map { it.jsonObject } ?: listOf(el)
        incoming.forEach { require(it["id"] != null && it["palette"] != null) { "Cada tema necesita id y palette" } }
        val current = userThemesFile().takeIf { it.exists() }?.let {
            (QJson.parseToJsonElement(it.readText()).jsonObject["themes"] as JsonArray).map { e -> e.jsonObject }
        } ?: emptyList()
        val merged = LinkedHashMap<String, JsonObject>()
        (current + incoming).forEach { merged[it["id"]!!.jsonPrimitive.content] = it }
        userThemesFile().writeText(QJson.encodeToString(JsonObject(mapOf("schemaVersion" to kotlinx.serialization.json.JsonPrimitive(1), "themes" to JsonArray(merged.values.toList())))))
        return incoming.size
    }

    fun themesJson(ctx: Context): String = QJson.encodeToString(JsonObject(mapOf("themes" to JsonArray(themes(ctx)))))

    // ---------- Snippets ----------
    fun snippets(ctx: Context): List<Snippet> {
        val f = userSnippetsFile()
        val text = if (f.exists()) f.readText() else asset(ctx, "config/snippets.json")
        return runCatching { QJson.decodeFromString<SnippetFile>(text).snippets }
            .getOrElse { QJson.decodeFromString<SnippetFile>(asset(ctx, "config/snippets.json")).snippets }
    }

    fun saveSnippets(list: List<Snippet>) =
        userSnippetsFile().writeText(QJson.encodeToString(SnippetFile(1, list)))

    fun resetSnippets() { userSnippetsFile().delete() }

    fun snippetsJson(ctx: Context): String = QJson.encodeToString(SnippetFile(1, snippets(ctx)))

    fun importSnippets(ctx: Context, text: String): Int {
        val incoming = QJson.decodeFromString<SnippetFile>(text).snippets
        val merged = LinkedHashMap<String, Snippet>()
        (snippets(ctx) + incoming).forEach { merged[it.id] = it }
        saveSnippets(merged.values.toList())
        return incoming.size
    }
}
