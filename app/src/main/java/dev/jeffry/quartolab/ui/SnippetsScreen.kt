package dev.jeffry.quartolab.ui

import android.net.Uri
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import dev.jeffry.quartolab.data.Config
import dev.jeffry.quartolab.data.Snippet

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SnippetsScreen(onBack: () -> Unit) {
    val ctx = LocalContext.current
    var list by remember { mutableStateOf(Config.snippets(ctx)) }
    var editing by remember { mutableStateOf<Snippet?>(null) }
    var filter by remember { mutableStateOf("all") }
    var menu by remember { mutableStateOf(false) }

    fun save(newList: List<Snippet>) { list = newList; Config.saveSnippets(newList) }

    val importer = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        runCatching { Config.importSnippets(ctx, ctx.contentResolver.openInputStream(uri)!!.bufferedReader().use { it.readText() }) }
            .onSuccess { list = Config.snippets(ctx); Toast.makeText(ctx, "$it snippet(s) importado(s)", Toast.LENGTH_SHORT).show() }
            .onFailure { Toast.makeText(ctx, "JSON no válido: ${it.message}", Toast.LENGTH_LONG).show() }
    }
    val exporter = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri: Uri? ->
        uri ?: return@rememberLauncherForActivityResult
        ctx.contentResolver.openOutputStream(uri, "wt")!!.use { it.write(Config.snippetsJson(ctx).toByteArray()) }
        Toast.makeText(ctx, "Exportado", Toast.LENGTH_SHORT).show()
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Snippets") },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Volver") } },
                actions = {
                    IconButton({ menu = true }) { Icon(Icons.Default.MoreVert, "Más") }
                    DropdownMenu(menu, { menu = false }) {
                        DropdownMenuItem({ Text("Importar JSON…") }, { menu = false; importer.launch(arrayOf("application/json", "*/*")) })
                        DropdownMenuItem({ Text("Exportar JSON…") }, { menu = false; exporter.launch("snippets.json") })
                        DropdownMenuItem({ Text("Restaurar predeterminados") }, { menu = false; Config.resetSnippets(); list = Config.snippets(ctx) })
                    }
                },
            )
        },
        floatingActionButton = {
            FloatingActionButton({ editing = Snippet(id = "s" + System.currentTimeMillis(), engine = "python", title = "", body = "") }) {
                Icon(Icons.Default.Add, "Nuevo")
            }
        },
    ) { pad ->
        Column(Modifier.padding(pad)) {
            Row(Modifier.padding(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("all" to "Todos", "python" to "Python", "r" to "R", "markdown" to "Markdown").forEach { (k, l) ->
                    FilterChip(filter == k, { filter = k }, label = { Text(l) })
                }
            }
            LazyColumn(contentPadding = PaddingValues(bottom = 96.dp)) {
                items(list.filter { filter == "all" || it.engine == filter }, key = { it.id }) { s ->
                    ListItem(
                        headlineContent = { Text(s.title) },
                        supportingContent = { Text("${s.engine} · ${s.category} · ${s.trigger}") },
                        modifier = Modifier.clickable { editing = s },
                    )
                }
            }
        }
    }

    editing?.let { s ->
        var title by remember(s) { mutableStateOf(s.title) }
        var trigger by remember(s) { mutableStateOf(s.trigger) }
        var category by remember(s) { mutableStateOf(s.category) }
        var engine by remember(s) { mutableStateOf(s.engine) }
        var body by remember(s) { mutableStateOf(s.body) }
        val exists = list.any { it.id == s.id }
        AlertDialog(
            onDismissRequest = { editing = null },
            title = { Text(if (exists) "Editar snippet" else "Nuevo snippet") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedTextField(title, { title = it }, label = { Text("Título") }, singleLine = true)
                    OutlinedTextField(trigger, { trigger = it }, label = { Text("Atajo (p. ej. !lm)") }, singleLine = true)
                    OutlinedTextField(category, { category = it }, label = { Text("Categoría") }, singleLine = true)
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        listOf("python", "r", "markdown").forEach { e -> FilterChip(engine == e, { engine = e }, label = { Text(e) }) }
                    }
                    OutlinedTextField(body, { body = it }, label = { Text("Código  (\${1:marcador} = campo editable)") },
                        minLines = 5, textStyle = LocalTextStyle.current.copy(fontFamily = FontFamily.Monospace))
                }
            },
            confirmButton = {
                TextButton({
                    val n = s.copy(title = title.ifBlank { "Sin título" }, trigger = trigger, category = category, engine = engine, body = body)
                    save(if (exists) list.map { if (it.id == s.id) n else it } else list + n)
                    editing = null
                }) { Text("Guardar") }
            },
            dismissButton = {
                Row {
                    if (exists) TextButton({ save(list.filterNot { it.id == s.id }); editing = null }) { Text("Eliminar", color = MaterialTheme.colorScheme.error) }
                    TextButton({ editing = null }) { Text("Cancelar") }
                }
            },
        )
    }
}
