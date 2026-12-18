package dev.jeffry.quartolab.ui

import android.net.Uri
import android.text.format.DateUtils
import android.text.format.Formatter
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.InsertDriveFile
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.jeffry.quartolab.data.Storage
import java.io.File

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(onOpen: (String) -> Unit, onSettings: () -> Unit) {
    val ctx = LocalContext.current
    var tab by remember { mutableIntStateOf(0) }
    var refresh by remember { mutableIntStateOf(0) }
    val notebooks = remember(refresh) { Storage.listNotebooks() }
    val data = remember(refresh) { Storage.listData() }
    var newDialog by remember { mutableStateOf(false) }
    var menuFor by remember { mutableStateOf<File?>(null) }
    var renameFor by remember { mutableStateOf<File?>(null) }
    var shareTarget by remember { mutableStateOf<File?>(null) }

    val importNb = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris: List<Uri> ->
        uris.forEach { uri ->
            runCatching {
                Storage.importNotebook(ctx, uri)
            }.onFailure { Toast.makeText(ctx, "No se pudo importar: ${it.message}", Toast.LENGTH_LONG).show() }
        }
        refresh++
    }
    val importData = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris: List<Uri> ->
        uris.forEach { runCatching { Storage.importUri(ctx, it, Storage.dataDir) } }
        if (uris.isNotEmpty()) Toast.makeText(ctx, "Disponible en Python y R por su nombre (p. ej. read.csv(\"archivo.csv\"))", Toast.LENGTH_LONG).show()
        refresh++
    }
    val exportLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("*/*")) { uri ->
        val f = shareTarget; shareTarget = null
        if (uri != null && f != null) runCatching { Storage.writeToUri(ctx, uri, f.readBytes()) }
            .onSuccess { Toast.makeText(ctx, "Exportado", Toast.LENGTH_SHORT).show() }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Quarto Lab") },
                actions = {
                    IconButton(onClick = { if (tab == 0) importNb.launch(arrayOf("*/*")) else importData.launch(arrayOf("*/*")) }) {
                        Icon(Icons.Default.FileOpen, "Importar")
                    }
                    IconButton(onClick = onSettings) { Icon(Icons.Default.Settings, "Configuración") }
                },
            )
        },
        floatingActionButton = {
            if (tab == 0) ExtendedFloatingActionButton(onClick = { newDialog = true }, icon = { Icon(Icons.Default.Add, null) }, text = { Text("Nuevo") })
            else ExtendedFloatingActionButton(onClick = { importData.launch(arrayOf("*/*")) }, icon = { Icon(Icons.Default.UploadFile, null) }, text = { Text("Importar datos") })
        },
    ) { pad ->
        Column(Modifier.padding(pad).fillMaxSize()) {
            TabRow(selectedTabIndex = tab) {
                Tab(tab == 0, { tab = 0 }, text = { Text("Cuadernos (${notebooks.size})") })
                Tab(tab == 1, { tab = 1 }, text = { Text("Datos (${data.size})") })
            }
            if (tab == 0) {
                // Acceso fijo en Inicio: no depende del contenido de la lista ni de su desplazamiento.
                OutlinedButton(
                    onClick = {
                        runCatching { Storage.ensurePackageLab(ctx) }
                            .onSuccess { refresh++; onOpen(it.name) }
                            .onFailure { Toast.makeText(ctx, "No se pudo recuperar el cuaderno. Consulta Descargas.", Toast.LENGTH_LONG).show() }
                    },
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
                ) {
                    Icon(Icons.Default.Science, contentDescription = null)
                    Spacer(Modifier.width(8.dp))
                    Text("Laboratorio de paquetes")
                }
                if (notebooks.isEmpty()) Empty("Crea un cuaderno .qmd o .ipynb con el botón Nuevo.")
                LazyColumn(Modifier.weight(1f).fillMaxWidth(), contentPadding = PaddingValues(bottom = 96.dp)) {
                    items(notebooks, key = { it.name }) { f ->
                        FileRow(f, icon = { Icon(if (f.name.endsWith(".ipynb")) Icons.Default.DataObject else Icons.Default.Description, null) },
                            onClick = { onOpen(f.name) }, onLong = { menuFor = f })
                    }
                }
            } else {
                Text(
                    "Archivos compartidos por Python y R. Léelos por su nombre: pd.read_csv(\"x.csv\") o read.csv(\"x.csv\").",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(16.dp, 12.dp),
                )
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 96.dp)) {
                    items(data, key = { it.name }) { f ->
                        FileRow(f, icon = { Icon(Icons.AutoMirrored.Filled.InsertDriveFile, null) },
                            onClick = { menuFor = f }, onLong = { menuFor = f })
                    }
                }
            }
        }
    }

    if (newDialog) NewNotebookDialog(onDismiss = { newDialog = false }) { name, ext ->
        newDialog = false
        val fileName = Storage.uniqueName(Storage.safeName(name).ifBlank { "cuaderno" }, ext)
        onOpen(fileName) // el editor crea el contenido inicial y lo guarda
    }

    menuFor?.let { f ->
        val isNb = f.parentFile == Storage.notebooksDir
        AlertDialog(
            onDismissRequest = { menuFor = null },
            title = { Text(f.name, maxLines = 2, overflow = TextOverflow.Ellipsis) },
            text = {
                Column {
                    if (isNb) TextButton({ menuFor = null; onOpen(f.name) }) { Text("Abrir") }
                    TextButton({ menuFor = null; renameFor = f }) { Text("Renombrar") }
                    if (isNb) TextButton({
                        menuFor = null
                        f.copyTo(File(f.parentFile, Storage.uniqueName(f.nameWithoutExtension + "-copia", f.extension)))
                        refresh++
                    }) { Text("Duplicar") }
                    TextButton({ menuFor = null; shareTarget = f; exportLauncher.launch(f.name) }) { Text("Exportar a otra carpeta…") }
                    TextButton({ menuFor = null; f.delete(); refresh++ }) { Text("Eliminar", color = MaterialTheme.colorScheme.error) }
                }
            },
            confirmButton = {}, dismissButton = { TextButton({ menuFor = null }) { Text("Cerrar") } },
        )
    }

    renameFor?.let { f ->
        var name by remember(f) { mutableStateOf(f.nameWithoutExtension) }
        AlertDialog(
            onDismissRequest = { renameFor = null },
            title = { Text("Renombrar") },
            text = { OutlinedTextField(name, { name = it }, singleLine = true, suffix = { Text(".${f.extension}") }) },
            confirmButton = {
                TextButton({
                    val target = File(f.parentFile, Storage.safeName("$name.${f.extension}"))
                    if (!target.exists()) f.renameTo(target)
                    renameFor = null; refresh++
                }) { Text("Guardar") }
            },
            dismissButton = { TextButton({ renameFor = null }) { Text("Cancelar") } },
        )
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun FileRow(f: File, icon: @Composable () -> Unit, onClick: () -> Unit, onLong: () -> Unit) {
    val ctx = LocalContext.current
    ListItem(
        leadingContent = icon,
        headlineContent = { Text(f.name, maxLines = 1, overflow = TextOverflow.Ellipsis) },
        supportingContent = {
            Text("${Formatter.formatShortFileSize(ctx, f.length())} · ${DateUtils.getRelativeTimeSpanString(f.lastModified())}")
        },
        modifier = Modifier.combinedClickable(onClick = onClick, onLongClick = onLong),
    )
}

@Composable
private fun Empty(msg: String) {
    Box(Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {
        Text(msg, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun NewNotebookDialog(onDismiss: () -> Unit, onCreate: (String, String) -> Unit) {
    var name by remember { mutableStateOf("analisis") }
    var ext by remember { mutableStateOf("qmd") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Nuevo cuaderno") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(name, { name = it }, label = { Text("Nombre") }, singleLine = true)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(ext == "qmd", { ext = "qmd" }); Text("Quarto (.qmd)")
                    Spacer(Modifier.width(12.dp))
                    RadioButton(ext == "ipynb", { ext = "ipynb" }); Text("Jupyter (.ipynb)")
                }
            }
        },
        confirmButton = { TextButton({ onCreate(name, ext) }) { Text("Crear") } },
        dismissButton = { TextButton(onDismiss) { Text("Cancelar") } },
    )
}
