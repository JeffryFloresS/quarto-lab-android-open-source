package dev.jeffry.quartolab.ui

import android.net.Uri
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import dev.jeffry.quartolab.BuildConfigInfo
import dev.jeffry.quartolab.PortalUpdates
import dev.jeffry.quartolab.data.RPackageStore
import dev.jeffry.quartolab.python.PythonKernel
import org.json.JSONObject
import kotlinx.coroutines.launch
import dev.jeffry.quartolab.data.Config
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(onBack: () -> Unit, onSnippets: () -> Unit, onThemeChanged: () -> Unit) {
    val ctx = LocalContext.current
    var refresh by remember { mutableIntStateOf(0) }
    val themes = remember(refresh) { Config.themes(ctx) }
    var selected by remember { mutableStateOf(Config.selectedThemeId(ctx)) }
    var scale by remember { mutableFloatStateOf(Config.fontScale(ctx)) }

    var autoCheck by remember { mutableStateOf(PortalUpdates.autoCheck(ctx)) }
    var checking by remember { mutableStateOf(false) }
    var updateStatus by remember { mutableStateOf("") }
    var packageQuery by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()
    val rEntries = remember { RPackageStore.entries(ctx) }
    var rDownloaded by remember { mutableStateOf(emptySet<String>()) }
    var rBusy by remember { mutableStateOf(false) }
    var rMessage by remember { mutableStateOf("") }
    LaunchedEffect(Unit) { rDownloaded = RPackageStore.downloaded(ctx) }
    var packageStatus by remember { mutableStateOf(JSONObject()) }
    var packageBusy by remember { mutableStateOf(false) }
    var packageMessage by remember { mutableStateOf("") }
    LaunchedEffect(Unit) {
        runCatching { JSONObject(PythonKernel.packageStatus()) }.onSuccess { packageStatus = it }
    }

    val importTheme = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        runCatching {
            val text = ctx.contentResolver.openInputStream(uri)!!.bufferedReader().use { it.readText() }
            Config.importThemes(ctx, text)
        }.onSuccess { Toast.makeText(ctx, "$it tema(s) importado(s)", Toast.LENGTH_SHORT).show(); refresh++ }
            .onFailure { Toast.makeText(ctx, "JSON no válido: ${it.message}", Toast.LENGTH_LONG).show() }
    }

    Scaffold(topBar = {
        TopAppBar(title = { Text("Ajustes") }, navigationIcon = {
            IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Volver") }
        })
    }) { pad ->
        Column(Modifier.padding(pad).verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Tema", style = MaterialTheme.typography.titleMedium)
            themes.forEach { t ->
                val id = t["id"]!!.jsonPrimitive.content
                val p = t["palette"]!!.jsonObject
                fun col(k: String) = runCatching { Color(android.graphics.Color.parseColor(p[k]!!.jsonPrimitive.content)) }.getOrDefault(Color.Gray)
                Row(
                    Modifier.fillMaxWidth().clip(MaterialTheme.shapes.medium)
                        .border(1.dp, if (id == selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outline, MaterialTheme.shapes.medium)
                        .clickable { selected = id; Config.setTheme(ctx, id); onThemeChanged() }
                        .padding(12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(id == selected, { selected = id; Config.setTheme(ctx, id); onThemeChanged() })
                    Column(Modifier.weight(1f)) {
                        Text(t["name"]?.jsonPrimitive?.content ?: id)
                        Text(if (t["mode"]?.jsonPrimitive?.content == "light") "Claro" else "Oscuro",
                            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    listOf("background", "surface", "primary", "onSurface").forEach { k ->
                        Box(Modifier.padding(2.dp).size(20.dp).clip(CircleShape).background(col(k)).border(1.dp, Color.Gray, CircleShape))
                    }
                }
            }
            OutlinedButton(onClick = { importTheme.launch(arrayOf("application/json", "text/*", "*/*")) }) { Text("Importar tema JSON…") }

            HorizontalDivider()
            Text("Tamaño de letra: ${"%.0f".format(scale * 100)} %", style = MaterialTheme.typography.titleMedium)
            Slider(scale, { scale = it }, valueRange = 0.8f..1.5f, steps = 6,
                onValueChangeFinished = { Config.setFontScale(ctx, scale); onThemeChanged() })

            HorizontalDivider()
            ListItem(
                headlineContent = { Text("Snippets") },
                supportingContent = { Text("Plantillas locales de código (JSON). Escribe el atajo, p. ej. !lm, en una celda.") },
                trailingContent = { Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null) },
                modifier = Modifier.clickable(onClick = onSnippets),
            )

            HorizontalDivider()
            Text("Recursos y actualizaciones", style = MaterialTheme.typography.titleMedium)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Comprobar versiones al abrir la app", Modifier.weight(1f))
                Switch(checked = autoCheck, onCheckedChange = { autoCheck = it; PortalUpdates.setAutoCheck(ctx, it) })
            }
            Text("Solo consulta el archivo público de versiones; no envía cuadernos ni datos personales.", style = MaterialTheme.typography.bodySmall)
            OutlinedButton(enabled = !checking, onClick = {
                checking = true
                scope.launch {
                    try { updateStatus = PortalUpdates.check(ctx).message } finally { checking = false }
                }
            }) { Text(if (checking) "Consultando…" else "Buscar actualizaciones") }
            if (updateStatus.isNotEmpty()) Text(updateStatus)
            OutlinedButton(onClick = { PortalUpdates.open(ctx, PortalUpdates.DOWNLOAD) }) { Text("Descargas de Quarto Lab") }
            OutlinedButton(onClick = { PortalUpdates.open(ctx, PortalUpdates.PORTAL) }) { Text("Abrir portal Estadígrafa UCR") }
            OutlinedButton(onClick = { PortalUpdates.open(ctx, PortalUpdates.LABS) }) { Text("Laboratorios y catálogo") }
            HorizontalDivider()
            Text("Catálogo de paquetes", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(value = packageQuery, onValueChange = { packageQuery = it }, label = { Text("Buscar paquete de Python o R") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Text("Instalación de prueba: paquetes Python puros, versiones fijadas y verificadas por SHA-256. Requiere Internet para descargar; luego funciona offline.", style = MaterialTheme.typography.bodySmall)
            for (name in listOf("mpmath", "sympy").filter { it.contains(packageQuery.trim(), ignoreCase = true) || "Python".contains(packageQuery.trim(), ignoreCase = true) }) {
                val item = packageStatus.optJSONObject(name)
                val state = item?.optString("state")
                val label = when (state) {
                    "installed" -> "Instalado ${item?.optString("installed")}"
                    "other_version" -> "Otra versión presente; no se sobrescribe"
                    "available" -> "Disponible para prueba · ${item?.optString("version")}"
                    else -> "Gestor no disponible o inicializando"
                }
                ListItem(headlineContent = { Text(name) }, supportingContent = { Text(label) }, trailingContent = {
                    if (state == "available") OutlinedButton(enabled = !packageBusy, onClick = {
                        packageBusy = true
                        packageMessage = "Descargando y comprobando $name…"
                        scope.launch {
                            try {
                                val result = JSONObject(PythonKernel.installPackage(name))
                                packageMessage = result.optString("message")
                                packageStatus = JSONObject(PythonKernel.packageStatus())
                            } catch (e: kotlinx.coroutines.CancellationException) { throw e }
                            catch (_: Exception) { packageMessage = "No fue posible consultar el gestor." }
                            finally { packageBusy = false }
                        }
                    }) { Text("Instalar") }
                })
            }
            if (packageBusy) LinearProgressIndicator(Modifier.fillMaxWidth())
            if (packageMessage.isNotEmpty()) Text(packageMessage)
            Text("Paquetes R (webR 4.6)", style = MaterialTheme.typography.titleMedium)
            if (rEntries.isEmpty()) Text("No hay paquetes curados disponibles para esta compilación.")
            Text("Descarga el binario verificado; reabre el cuaderno R y ejecuta library(nombre). Se carga desde el dispositivo sin Internet.", style = MaterialTheme.typography.bodySmall)
            for (entry in rEntries.filter { it.name.contains(packageQuery.trim(), ignoreCase = true) || packageQuery.trim().equals("R", true) }) {
                val isDownloaded = entry.name in rDownloaded
                ListItem(headlineContent = { Text("R · ${entry.name} ${entry.version}") }, supportingContent = {
                    Text(entry.description + if (isDownloaded) "\nDescargado y verificado · ejecutar library(${entry.name})" else "\nDisponible para descarga de prueba")
                }, trailingContent = {
                    if (!isDownloaded) OutlinedButton(enabled = !rBusy, onClick = {
                        rBusy = true
                        rMessage = "Descargando ${entry.name}…"
                        scope.launch {
                            try {
                                rMessage = RPackageStore.download(ctx, entry.name).message
                                rDownloaded = RPackageStore.downloaded(ctx)
                            } catch (e: kotlinx.coroutines.CancellationException) { throw e }
                            catch (_: Exception) { rMessage = "No se pudo consultar el catálogo R." }
                            finally { rBusy = false }
                        }
                    }) { Text("Descargar") }
                })
                if (isDownloaded) Text(entry.example, style = MaterialTheme.typography.bodySmall)
            }
            if (rBusy) LinearProgressIndicator(Modifier.fillMaxWidth())
            if (rMessage.isNotEmpty()) Text(rMessage)
            Text("Incluido: previsto en la compilación. No verificado: instalación externa no habilitada.", style = MaterialTheme.typography.bodySmall)
            val matches = PortalUpdates.packages.filter { it.contains(packageQuery.trim(), ignoreCase = true) }
            if (matches.isEmpty() && listOf("mpmath", "sympy").none { it.contains(packageQuery.trim(), ignoreCase = true) } && rEntries.none { it.name.contains(packageQuery.trim(), ignoreCase = true) }) Text("No verificado: no hay evidencia de instalación compatible para esta búsqueda.")
            matches.forEach { Text(it, style = MaterialTheme.typography.bodySmall) }
            HorizontalDivider()
            Text("Acerca de", style = MaterialTheme.typography.titleMedium)
            Text(BuildConfigInfo.about(ctx), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
