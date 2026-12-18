# Quarto Lab Android

Cuadernos computacionales para Android con Python y R, edición matemática y cálculo local. Proyecto educativo independiente, impulsado y supervisado por **Jeffry Joel Flores Salgado**, con apoyo de herramientas de inteligencia artificial.

## Descargas y recursos

- [Portal educativo](https://estadigrafa-ucr.onrender.com/)
- [Quarto Lab: descargas y estado de versiones](https://estadigrafa-ucr.onrender.com/apk/)
- [Catálogo didáctico](https://estadigrafa-ucr.onrender.com/recursos/)
- [Laboratorios](https://estadigrafa-ucr.onrender.com/recursos/laboratorios/)

La versión 0.2.0 fue validada en Android y publicada con la firma de la edición original. Esta edición pública contiene el código fuente. La descarga pública del APK firmado se habilitará cuando se complete el inventario y los requisitos de redistribución de sus dependencias. La página de descargas informa del estado vigente. El APK es ARM64 y requiere Android 8.0 o posterior. Exporta tus cuadernos antes de actualizar. No instales una edición debug sobre la estable: usan identificadores distintos.

## Qué incluye

| Capa | Tecnología |
|---|---|
| Interfaz nativa | Kotlin + Jetpack Compose (inicio, archivos, ajustes, temas, snippets) |
| Editor de cuadernos | WebView local: CodeMirror 6, markdown-it, KaTeX (fuentes empaquetadas) |
| Formatos | `.qmd` (YAML + chunks `{python}` / `{r}`) y `.ipynb` (nbformat 4; celdas R como `%%R`) |
| Python 3.10 | Chaquopy: NumPy 1.23, Pandas 1.5, SciPy 1.8, Matplotlib 3.6, statsmodels 0.14 |
| R 4.6 | webR 0.6.1 (WebAssembly) + ggplot2, dplyr, tidyr, readr, MASS, Matrix, lme4, psych, lavaan |
| Python ↔ R | Carpeta compartida **Datos**: `qlab.share(df, "x")` en Python → `qlab_get("x")` en R, y al revés |

```
┌ Compose (Home · Ajustes · Snippets · Temas) ─────────────────────────┐
│  NotebookScreen → WebView https://appassets.androidplatform.net/app/ │
│     CodeMirror · markdown-it + KaTeX · qmd.js / ipynb.js            │
├─────────────── QLabBridge (@JavascriptInterface) ────────────────────┤
│  PythonKernel (Chaquopy, hilo dedicado)   │  webR (Web Worker, WASM) │
│  cwd = filesDir/datos  ◄──── sincronización base64 ────► /home/web_user/datos │
└──────────────────────────────────────────────────────────────────────┘
```

## Cinta de opciones (celdas de texto)

Al editar una celda de texto aparece una cinta tipo Word, todo local y sin conexión:

- **Inicio**: negrita, cursiva, subrayado, tachado, resaltado, super/subíndice, colores, títulos, listas, citas, alineación.
- **Insertar**: generador de tablas (filas, columnas, alineación, título), enlaces, imágenes, notas al pie, bloques de código, cuadros (nota, sugerencia, advertencia…).
- **Ecuación**: ecuación en línea, en bloque y numerada con referencias (`@eq-x`), editor visual (MathLive con teclado matemático), fracciones, raíces, sumas, integrales, límites, generador de matrices (pmatrix, bmatrix, determinante, aumentada, m×n general) y de sistemas de ecuaciones.
- **Símbolos**: griego, operadores, relaciones, flechas, conjuntos y lógica.
- **Mat. avanzada**: cálculo y análisis (límites ε-δ, Taylor, gradiente, jacobiana, hessiana, Green, EDO), álgebra lineal, probabilidad y estadística, álgebra, conjuntos y matemática discreta.
- **Teoremas**: teorema, lema, corolario, proposición, definición, ejemplo, ejercicio, observación y demostración, con numeración automática y referencias cruzadas (`@thm-x`).

Las plantillas dejan campos resaltados; se recorren con ⇥ (Tab). La sintaxis es compatible con Quarto (`::: {#thm-x}`, `$$ … $$ {#eq-x}`, `[texto]{.underline}`).

## Uso rápido

- ▶ ejecuta una celda; **▶ Todo** ejecuta el cuaderno completo. Con teclado físico funciona `Shift+Enter`.
- Toca dos veces un bloque de texto para editarlo.
- Toca la etiqueta **MD / Py / R** de una celda para cambiar su tipo.
- `{ }` abre el buscador de snippets. También puedes escribir el atajo (`!lm`, `!gg`, `!ttest`, `!cfa`, …) dentro de la celda.
- El menú ⋮ exporta `.qmd`, `.ipynb` o HTML autocontenido, edita el encabezado YAML y reinicia los motores.
- La pestaña **Datos** importa CSV, XLSX o RDS. Python y R los leen por su nombre: `pd.read_csv("x.csv")` o `read.csv("x.csv")`.
- Los temas se importan como JSON desde Ajustes, con el mismo esquema que `app/src/main/assets/config/themes.json`.

## Desarrollo

```bash
# Requisitos: JDK 17, Android SDK 35, Node 20, Python 3.10
./scripts/setup.sh                 # bundle web + webR + paquetes R offline
export QLAB_BUILD_PYTHON=$(which python3.10)
./gradlew assembleDebug            # APK en app/build/outputs/apk/debug/
cd web && npm test                 # pruebas de los formatos .qmd/.ipynb
```

- **Agregar paquetes R:** edita `scripts/r-packages.txt`. Las dependencias se resuelven solas desde repo.r-wasm.org en tiempo de compilación.
- **Agregar paquetes Python:** agrega `install(...)` en `app/build.gradle.kts`, pero solo si existe la wheel `cp310 arm64_v8a` en <https://chaquo.com/pypi-13.1/> (o si el paquete es Python puro).
- **Probar el editor en el PC:** `cd app/src/main/assets/web && python3 -m http.server`, luego abre `http://localhost:8000/app/index.html`. R funciona en el navegador; Python solo dentro de Android.

## Limitaciones conocidas

- **APK de ~230 MB, solo ARM64.** Python científico pesa unos 70 MB y webR con los paquetes R unos 110 MB.
- **Python 3.10 con versiones fijas:** es el perfil comprobado con las dependencias científicas de esta edición. Paquetes como scikit-learn o pingouin no tienen wheel para Android.
- **R vía WebAssembly:** solo funcionan los paquetes publicados para webR. La disponibilidad depende del repositorio r-wasm. Es entre 1.5 y 3 veces más lento que R nativo y no admite interrupción (el canal PostMessage no la soporta). Un bucle infinito se corta saliendo del cuaderno.
- **Python tampoco se puede interrumpir a mitad de una celda**, porque Chaquopy no lo expone. "Reiniciar" borra las variables.
- **Manim no es viable en el teléfono**, porque necesita Cairo, Pango, FFmpeg y LaTeX completo. Alternativas: `matplotlib.animation` → GIF, o renderizar Manim en el PC y adjuntar el video.
- **No es Quarto real:** no incluye Pandoc ni render a PDF. Los `.qmd` son válidos para `quarto render` en el PC.



## Gestor de paquetes e integración

- Python: instalación explícita de SymPy y mpmath desde artefactos puros seleccionados, verificados por versión y SHA-256.
- R: descarga curada de moments, nortest y pracma desde r-wasm, con versión y huella comprobadas. Los otros paquetes se clasifican según disponibilidad comprobada.
- Inicio: acceso al laboratorio de paquetes, a los recursos del portal y a Configuración.
- La comprobación de versiones es opcional y usa HTTPS. El cálculo es local y no requiere conexión. La app no instala actualizaciones automáticamente.
- No ejecutes cuadernos ni código de procedencia desconocida: la ejecución de celdas no constituye un entorno aislado de seguridad.

## Contribuciones y créditos

Las contribuciones son bienvenidas. Describe el cambio, añade pruebas y evita incluir archivos de usuarios, credenciales, certificados privados, material de terceros sin permiso o datos personales. El proyecto no implica afiliación ni respaldo institucional de la Universidad de Costa Rica, de Quarto, Jupyter, Posit o los proyectos de los que depende.

El código original se distribuye bajo MIT; consulta [LICENSE](LICENSE), [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) y [CITATION.cff](CITATION.cff). Las dependencias, fuentes y motores externos conservan sus respectivas licencias. Los recursos didácticos originales se podrán publicar por separado bajo CC BY 4.0 cuando corresponda; no se concede licencia sobre libros y materiales de terceros.

Cita sugerida: Flores Salgado, J. J. (2026). *Quarto Lab Android* (versión 0.2.0) [Software]. https://estadigrafa-ucr.onrender.com/apk/
