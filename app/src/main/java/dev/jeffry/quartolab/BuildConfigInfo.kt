package dev.jeffry.quartolab

import android.content.Context
import androidx.core.content.pm.PackageInfoCompat

object BuildConfigInfo {
    fun about(ctx: Context): String {
        val pi = ctx.packageManager.getPackageInfo(ctx.packageName, 0)
        val webr = runCatching { ctx.assets.open("web/webr/VERSION").bufferedReader().readText().trim() }.getOrDefault("?")
        return """
            Quarto Lab ${pi.versionName} (${PackageInfoCompat.getLongVersionCode(pi)})
            Cálculo local sin Internet. Consulta de versiones opcional; sin IA.
            Python ${BuildConfig.PYTHON_SERIES} (Chaquopy): NumPy, Pandas, SciPy, Matplotlib, statsmodels.
            R 4.6 (webR $webr): base + ggplot2, dplyr, tidyr, readr, lme4, psych, lavaan…
            Editor: CodeMirror 6 · Markdown: markdown-it · LaTeX: KaTeX.
        """.trimIndent()
    }
}
