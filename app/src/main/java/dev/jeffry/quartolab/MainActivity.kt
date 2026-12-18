package dev.jeffry.quartolab

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import dev.jeffry.quartolab.data.Config
import dev.jeffry.quartolab.data.Storage
import dev.jeffry.quartolab.ui.*
import java.net.URLDecoder
import java.net.URLEncoder

class MainActivity : ComponentActivity() {
    private var openRequest by mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        handleIntent(intent)
        setContent {
            val ctx = LocalContext.current
            var themeVersion by remember { mutableIntStateOf(0) }
            val theme = remember(themeVersion) { Config.theme(ctx) }
            val scale = remember(themeVersion) { Config.fontScale(ctx) }
            QLabTheme(theme, scale) {
                val nav = rememberNavController()
                LaunchedEffect(Unit) {
                    if (PortalUpdates.autoCheck(ctx)) {
                        val result = PortalUpdates.check(ctx)
                        if (result.available) Toast.makeText(ctx, result.message, Toast.LENGTH_LONG).show()
                    }
                }
                LaunchedEffect(openRequest) {
                    openRequest?.let { nav.navigate("nb/" + URLEncoder.encode(it, "UTF-8")); openRequest = null }
                }
                NavHost(nav, startDestination = "home") {
                    composable("home") {
                        HomeScreen(
                            onOpen = { nav.navigate("nb/" + URLEncoder.encode(it, "UTF-8")) },
                            onSettings = { nav.navigate("settings") },
                        )
                    }
                    composable("nb/{name}") { entry ->
                        val name = URLDecoder.decode(entry.arguments?.getString("name") ?: "", "UTF-8")
                        // El tema forma parte de la clave para que el WebView lo recargue si cambia.
                        key(name, themeVersion) { NotebookScreen(name, onBack = { nav.popBackStack() }) }
                    }
                    composable("settings") {
                        SettingsScreen(onBack = { nav.popBackStack() }, onSnippets = { nav.navigate("snippets") },
                            onThemeChanged = { themeVersion++ })
                    }
                    composable("snippets") { SnippetsScreen(onBack = { nav.popBackStack() }) }
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    /** Abrir un .qmd/.ipynb desde otra app: se copia al almacenamiento interno y se abre. */
    private fun handleIntent(intent: Intent?) {
        val uri: Uri = intent?.takeIf { it.action == Intent.ACTION_VIEW }?.data ?: return
        runCatching { Storage.importNotebook(this, uri) }
            .onSuccess { openRequest = it.name }
            .onFailure { Toast.makeText(this, "No se pudo abrir: ${it.message}", Toast.LENGTH_LONG).show() }
    }
}
