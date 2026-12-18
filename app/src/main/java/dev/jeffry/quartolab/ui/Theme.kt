package dev.jeffry.quartolab.ui

import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.sp
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

/** Convierte el mismo theme.json que usa el WebView en un ColorScheme de Material 3. */
fun JsonObject.toColorScheme(): ColorScheme {
    val p = this["palette"]!!.jsonObject
    fun c(key: String, fallback: String) = Color(android.graphics.Color.parseColor(p[key]?.jsonPrimitive?.content ?: fallback))
    val dark = this["mode"]?.jsonPrimitive?.content != "light"
    val bg = c("background", "#121417"); val surface = c("surface", "#1C1F24"); val primary = c("primary", "#4FA3E0")
    val onSurface = c("onSurface", "#E6E8EB"); val onPrimary = c("onPrimary", "#FFFFFF")
    val muted = c("muted", "#8A9099"); val error = c("error", "#EF6B6B"); val border = c("border", "#2A2F36")
    return if (dark) darkColorScheme(
        primary = primary, onPrimary = onPrimary, background = bg, onBackground = onSurface,
        surface = surface, onSurface = onSurface, surfaceVariant = surface, onSurfaceVariant = muted,
        surfaceContainer = surface, surfaceContainerHigh = surface, outline = border, error = error,
        secondaryContainer = primary.copy(alpha = 0.25f), onSecondaryContainer = onSurface,
    ) else lightColorScheme(
        primary = primary, onPrimary = onPrimary, background = bg, onBackground = onSurface,
        surface = surface, onSurface = onSurface, surfaceVariant = bg, onSurfaceVariant = muted,
        surfaceContainer = surface, surfaceContainerHigh = surface, outline = border, error = error,
        secondaryContainer = primary.copy(alpha = 0.15f), onSecondaryContainer = onSurface,
    )
}

@Composable
fun QLabTheme(theme: JsonObject, fontScale: Float, content: @Composable () -> Unit) {
    val base = Typography()
    val t = base.copy(
        bodyLarge = base.bodyLarge.copy(fontSize = (16 * fontScale).sp),
        bodyMedium = base.bodyMedium.copy(fontSize = (14 * fontScale).sp),
        titleMedium = base.titleMedium.copy(fontSize = (16 * fontScale).sp),
    )
    MaterialTheme(colorScheme = theme.toColorScheme(), typography = t, content = content)
}
