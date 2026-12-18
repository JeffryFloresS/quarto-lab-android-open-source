# Componentes de terceros y distribución

La licencia MIT cubre el código original del proyecto; no sustituye las licencias de sus dependencias. Este inventario inicial de componentes y rutas de procedencia no es una certificación de cumplimiento de distribución binaria.

| Componente | Fuente y términos |
| --- | --- |
| R (4.6 en el perfil webR) | [Código fuente y documentación de licencias](https://www.r-project.org/Licenses/) |
| webR 0.6.1 | [Repositorio y versión de origen](https://github.com/r-wasm/webr/tree/v0.6.1) |
| Paquetes de R y dependencias transitivas | [Repositorio r-wasm](https://repo.r-wasm.org/) y [CRAN](https://cran.r-project.org/web/packages/) |
| CPython 3.10 | [Licencia Python](https://docs.python.org/3.10/license.html) |
| Chaquopy | [Código, licencia y documentación](https://github.com/chaquo/chaquopy) |
| NumPy, pandas, SciPy, Matplotlib, statsmodels | [NumPy](https://github.com/numpy/numpy), [pandas](https://github.com/pandas-dev/pandas), [SciPy](https://github.com/scipy/scipy), [Matplotlib](https://github.com/matplotlib/matplotlib), [statsmodels](https://github.com/statsmodels/statsmodels) |
| AndroidX, Kotlin y Gradle | [AndroidX](https://github.com/androidx/androidx), [Kotlin](https://github.com/JetBrains/kotlin), [Gradle](https://github.com/gradle/gradle) |
| Editor y renderizado | [CodeMirror](https://github.com/codemirror), [KaTeX](https://github.com/KaTeX/KaTeX), [MathLive](https://github.com/arnog/mathlive), [markdown-it](https://github.com/markdown-it/markdown-it), [Vite](https://github.com/vitejs/vite) |
| Paquetes descargables | [PyPI](https://pypi.org/), [CRAN](https://cran.r-project.org/) y [r-wasm](https://repo.r-wasm.org/) |

Las versiones concretas se especifican en `app/build.gradle.kts`, `web/package-lock.json`, `scripts/fetch_webr.sh`, `scripts/r-packages.txt` y los catálogos del código.

Antes de una distribución binaria pública: inventariar todos los componentes realmente incluidos (incluidos transitivos y fuentes), conservar avisos y textos de licencia, verificar obligaciones de código fuente correspondiente y proporcionar los archivos exigidos por las licencias aplicables. Los binarios WASM y los paquetes R requieren especial revisión de sus condiciones GPL u otras licencias. No redistribuir componentes con permisos inciertos. Quarto Lab no es el producto oficial Quarto ni Jupyter.


## Inventario comprobado del binario 0.2.0

El script [auditar_licencias_apk.py](scripts/auditar_licencias_apk.py) se ejecutó sobre el APK firmado cuyo SHA-256 es `51afadabc67ed7bb15ff2c881db8c03e0c79c3d4ddef1d20fe620cd83f794384`. El [registro reproducible](docs/inventario-apk-0.2.0.json) identifica 55 paquetes R (huellas de cada archivo, coincidencia exacta con el índice PACKAGES), 23 distribuciones Python con metadatos, 24 bibliotecas nativas visibles en la raíz del APK y 89 archivos de fuentes con extensiones conocidas. La etiqueta de licencia se reproduce de los metadatos; no implica una auditoría terminada. Hay 21 entradas R con GPL o LGPL en su declaración y seis distribuciones Python auxiliares Chaquopy sin campo de licencia declarado.

Pendiente antes de ofrecer el APK anónimo: verificar fuentes exactas de los paquetes R y webR y sus dependencias nativas; recoger avisos y licencias completos, incluidas las fuentes de MathLive/KaTeX y las transitivas de Android/Java/npm; comprobar compatibilidad y código fuente correspondiente según la licencia aplicable. El enlace de una página general del proyecto no reemplaza esa comprobación. Véase [GNU GPL FAQ](https://www.gnu.org/licenses/gpl-faq.html#UnchangedJustBinary). El repositorio público no contiene la clave de firma ni el APK.

Ejecución: `python3 scripts/auditar_licencias_apk.py Quarto-Lab-0.2.0.apk --output inventario.json`.
