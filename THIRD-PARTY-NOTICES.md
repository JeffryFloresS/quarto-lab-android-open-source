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


## Fuentes candidatas de R: versiones recuperadas

El [manifiesto de procedencia](docs/fuentes-r-0.2.0.json) registra los archivos fuente candidatos recuperados para los 55 paquetes R del APK, además de R 4.6.0 y webR 0.6.1. Se comprobó por DESCRIPTION el nombre, versión y coincidencia del campo License con el binario. Dos paquetes de desarrollo se localizaron mediante commits anteriores a la fecha de construcción que declaran la versión exacta. Los archivos, de 95.631.918 bytes en conjunto, se conservaron en un artefacto privado; el manifiesto registra las URL y las huellas verificadas.

Este resultado **no demuestra** que los archivos sean el código fuente correspondiente completo de los binarios Wasm. En particular, falta comprobar los commits de construcción usados por r-wasm, las modificaciones y las herramientas/dependencias de la compilación, y las obligaciones de distribución de los otros componentes. El [recolector](scripts/recolectar_fuentes_r.py) no ejecuta ni extrae archivos descargados. No se ofrece el APK como descarga pública hasta resolver la auditoría.

Referencias: [CRAN Sources](https://cran.r-project.org/sources.html), [Building R Packages](https://docs.r-wasm.org/webr/v0.6.0/building.html).


## Inventario ampliado de componentes, archivos internos y marcadores

El [registro complementario](docs/componentes-apk-0.2.0.json) se obtuvo sobre el mismo APK firmado 0.2.0, SHA-256 `51afadabc67ed7bb15ff2c881db8c03e0c79c3d4ddef1d20fe620cd83f794384`, y el lockfile de la etiqueta original (idéntico al de esta edición pública). Descubre 290 archivos nativos por extensión (285 ELF y 5 Wasm: incluye los archivos .imy de Chaquopy y las imágenes VFS de webR), 190 archivos de fuente por extensión (111 huellas distintas), 89 candidatos a avisos por nombre (85 huellas distintas), y 51 marcadores Android/Kotlin de versión, uno sin valor convencional. Se identificaron 45 entradas npm no exclusivamente de desarrollo y 58 exclusivamente de desarrollo, según lockfile. Las rutas, tamaños y huellas se registran sin distribuir el APK ni ejecutar su código. El inventario anterior no cubría los .imy ni VFS salvo los metadatos de las distribuciones Python.

Los marcadores de Android no son un grafo Maven resuelto; el lockfile no prueba que cada módulo aparezca efectivamente en el bundle. Los avisos candidatos deben revisarse y no necesariamente son textos de licencia. No se incluyen dependencias estáticamente enlazadas ni todos los archivos internos de los paquetes R .tgz. Queda recuperar y comprobar los textos y fuentes correspondientes, las recetas y modificaciones de compilación y la cobertura de avisos, antes de distribuir públicamente el binario.

Reproducción: `python3 scripts/auditar_componentes_apk.py Quarto-Lab-0.2.0.apk --lock web/package-lock.json --output componentes.json`. Prueba sintética: `python3 scripts/test_auditar_componentes_apk.py`.


## Verificación del binario oficial webR y paquetes npm

El [registro de los 116 archivos webR de la APK](docs/webr-apk-0.2.0.json) y el [cotejo del release oficial](docs/cotejo-webr-0.2.0.json) acreditan coincidencia byte a byte de **116/116** archivos, sin excedentes ni faltantes, al aplicar las transformaciones de `scripts/fetch_webr.sh` de la etiqueta original (descomprimir VFS, cambiar gzip=false, versión android1). El archivo de distribución oficial corresponde al SHA-256 publicado por GitHub para el release webR 0.6.1: `4835b6fe8b7955774a20b97313bb2e64bec28bc2c15ef15a63502be25b9def70`. Esto identifica el release binario de origen, no sustituye el código fuente correspondiente y su toolchain; las dependencias R adicionales siguen auditándose por separado.

Se recuperaron los **45/45** archivos npm candidatos no exclusivamente de desarrollo del lockfile original idéntico al de este repositorio; verificadas integridad SRI, identidad y versión de package.json y SHA-256 del archivo. El [manifiesto](docs/fuentes-npm-0.2.0.json) registra las huellas y ubicaciones. Cada candidato tenía un archivo de licencia localizado por nombre (45/45), cuyos textos originales se conservaron en [avisos-npm-0.2.0.txt](docs/avisos-npm-0.2.0.txt). No prueba inclusión de cada módulo en el JS compilado, ni cubre automáticamente todas las fuentes tipográficas, dependencias embebidas o componentes Android y Python. Las copias de los archivos npm y release binario webR se conservan en artefactos privados de auditoría temporales; no se ofrece descarga pública del APK aún.

Reproducción mediante `scripts/cotejar_fuentes_web.py`, prueba `python3 scripts/test_cotejar_fuentes_web.py`. No instala ni ejecuta dependencias ni publica el binario.


## Recetas candidatas de Chaquopy

La APK usa el plugin Chaquopy 17.2.0. Se cotejaron las versiones reales de los paquetes con las recetas de la etiqueta 17.2.0 y con el historial del repositorio oficial. El [registro de procedencia](docs/recetas-chaquopy-0.2.0.json) contiene 14 recetas candidatas, con commits y huellas Git, de las cuales seis requieren revisiones históricas (OpenBLAS, contourpy, matplotlib, NumPy, pandas y kiwisolver). La coincidencia de versiones de las recetas no demuestra la revisión exacta de los wheels, sus parches o toolchain. En especial libc++ y libgfortran remiten a herramientas externas. Se añadió el recolector estático de candidatos PyPI `scripts/recolectar_fuentes_python.py`, con prueba local, para las 17 distribuciones no auxiliares; recuperación completada. No instala ni ejecuta los paquetes.

El [manifiesto Python](docs/fuentes-python-0.2.0.json) confirma 17/17 archivos fuente candidatos de PyPI, con versión y nombre verificados en PKG-INFO y SHA-256 de los archivos coincidentes con los metadatos PyPI. Se conservaron 175.703.589 bytes en artefacto privado temporal y se revalidó cada hash tras descargarlo. Seis auxiliares Chaquopy se registran aparte, porque no se presume procedencia PyPI. Queda determinar fuentes, parches y herramientas de compilación correspondientes a los wheels/nativos reales, las dependencias Java y los avisos completos. No se declara cumplimiento de redistribución del APK.


## Inspección ELF y procedencia de toolchains

El [registro ELF](docs/elf-apk-0.2.0.json) conserva arquitectura, SONAME, DT_NEEDED, build ID y nota Android de 285 bibliotecas AArch64 del APK original con hashes verificados. Las notas identifican siete revisiones NDK: r22b (180), r27d (91), r27b (5), r18b (4), r27c (3), r27-beta1 (1), r25c (1). Nueve nombres requeridos tienen proveedores empaquetados candidatos; seis nombres sin proveedor empaquetado corresponden a dependencias de plataforma (libandroid, libc, libdl, liblog, libm, libz). No se demuestra la resolución efectiva de cada dependencia, ni se identifican todos los componentes enlazados estáticamente. Se localizaron cadenas candidatas CPython 3.10.22, OpenSSL 3.5.9 y SQLite 3.53.4. libc++_shared.so declara NDK r27-beta1 build 11883388; libgfortran.so.3 declara r18b build 5063045. Por tanto las recetas del plugin actual por sí solas no bastan para reconstruir el binario.

Se preparó un recolector de siete candidatos de fuentes (FreeType, libjpeg-turbo, libpng, OpenBLAS, CPython, OpenSSL y SQLite), además de candidatos Maven mapeados desde los [marcadores de versión](docs/marcadores-android-0.2.0.json); las fuentes de libc++/libgfortran siguen ligadas al toolchain. Se comprueban nombres, coordenadas POM, archivos fuente y checksums cuando están disponibles; no se ejecuta código. Fixture local en `scripts/test_auditoria_nativa.py`; no se distribuye el APK. Resultados de recuperación completados para el alcance descrito.


El [manifiesto de fuentes nativas](docs/fuentes-nativas-0.2.0.json) registra siete archivos candidatos recuperados (7/7), con raíz del archivo coincidente con versión y hashes revisados al descargar el artefacto privado. Las fuentes de libc++ y libgfortran requieren resolver sus toolchains y no se incluyen en ese conteo. El [manifiesto Maven](docs/fuentes-maven-0.2.0.json) registra 50/51 marcadores con candidatos de archivos fuente y POM de coordenadas coincidentes, todos con checksum publicado verificado; 13 candidatos a aviso identificados. El marcador androidx.arch.core:core-runtime contiene texto de una propiedad Gradle, no una versión, y sigue sin resolverse. Se está verificando un grafo de resolución desde la etiqueta original, sin compilar ni firmar; los candidatos actuales no son prueba de la resolución histórica o inclusión exacta. Los archivos fuente se conservan en artefactos privados temporales. Todavía falta establecer correspondencia, cobertura de licencias y fuentes duraderas para distribuir el APK.


## Resolución complementaria Maven de la etiqueta 0.2.0

Se resolvió releaseRuntimeClasspath de la etiqueta original c9ca5df69cc09430e35b8fbd7ae7b3af98f7b2f1 sin armar ni firmar APK. El marcador sin versión de androidx.arch.core:core-runtime tiene como candidato resuelto 2.2.0. El [registro del grafo](docs/grafo-maven-0.2.0.json) contiene 94 coordenadas de dependencias resueltas (se excluyen líneas que solo son restricciones); las 50 coordenadas de la recuperación por marcadores están presentes. Se recuperaron [41 archivos fuente adicionales y 3 POM de BOM](docs/fuentes-grafo-maven-0.2.0.json), con cero fallos de recuperación: los tres BOM (Compose, coroutines, serialization) no publican -sources.jar, son POM de gestión de versiones. Los 41 jars tienen checksum publicado verificado y los 44 POM fueron cotejados por coordenadas y hash. Resultado combinado: 91 fuentes candidatas, 3 POM BOM. Esto no prueba el grafo histórico exacto ni que todas las coordenadas estén empaquetadas; tampoco acredita fuentes correspondientes completas. Los archivos siguen en artefactos privados temporales de auditoría; no se publica APK.


## Tipografías y candidato LLVM de la versión 0.2.0

El [cotejo tipográfico](docs/tipografias-apk-0.2.0.json) inspecciona APK y ZIP internos Chaquopy: 187 archivos (168 hashes distintos) de extensiones ttf, otf, woff, woff2, afm, pfb, pfa, ttc. Los 187 coinciden byte a byte con artefactos ya recuperados: 79 KaTeX (39 también coinciden con MathLive), 10 Noto del release webR y 98 Matplotlib 3.6.0. Esto no prueba procedencia original de Noto respecto a webR ni cubre formatos no enumerados. Se conservan [metadatos de 30 TTF web](docs/metadatos-tipografias-web-0.2.0.json) con textos de copyright y licencia OFL 1.1 en tablas de nombres; [14 avisos Matplotlib contenidos en APK](docs/avisos-matplotlib-0.2.0.txt), con hashes de los archivos originales. El aviso OFL de Noto es idéntico en las revisiones candidatas etiquetas NotoSans-v2.015 y NotoSerif-v2.015 (c4a321e123e4d4ff315f57f4e0adf294fe3a95be), y NotoSansMono-v2.014 (9b7310b8f99fcd2583c49606e6aefca13a391350), acordes con versiones de tablas TTF. [Texto OFL candidato](docs/avisos-noto-candidato-OFL.txt), blob 6843f31878c9945e1e71e1baa275546b4eefead8. KaTeX tiene código de generación en https://github.com/KaTeX/KaTeX/tree/878a61be7743a8ec4ee725b0b5efa810b5167c79/src/fonts y scripts de construcción dockers/fonts; aún falta acreditar fuentes tipográficas editables y cobertura de avisos, no confundir licencia MIT de código JS con OFL de fuentes. Reproducción del cotejo mediante scripts/cotejar_fuentes_tipograficas.py y fixture asociado.

[Registro candidato LLVM](docs/toolchain-llvm-0.2.0.json): se localizó el commit oficial d8003a456d14a3deb8054cdaa529ffbf02d9b262, indicado en .comment de libc++_shared.so, cuyo __config declara _LIBCPP_VERSION 180000, coincidente con versión de Chaquopy. Se conservan textos de licencia de libcxx, libcxxabi, libunwind y LLVM de esa revisión como candidatos. La publicación oficial NDK r27-beta1 declara 27.0.11718014-beta1, mientras el ELF registra build 11883388; no equiparar esas revisiones de toolchain. Recuperación del archivo candidato LLVM iniciada en CI privada, no prueba fuente correspondiente completa. libgfortran y los parches de toolchain siguen pendientes.


### Seguimiento de recuperación LLVM

La primera ejecución privada 50230966434 rechazó la entrada explícita de directorio raíz del tar; corregido y probado. La segunda 50231348759 detectó una discrepancia de blob Git en libcxx/LICENSE.TXT: no se acepta ese tar como fuente verificada. El blob oficial se comprobó independientemente mediante respuesta base64 de GitHub y git hash-object. Se inicia recuperación por Git en 50231816349, que exige commit, árbol, cinco blobs y archivo final coincidentes. Tres pruebas locales pasan, incluida recuperación Git de un repositorio fixture. Se preservan los archivos de licencia oficiales candidatos desde respuestas base64, no textos normalizados. La fuente LLVM completa todavía no está acreditada.


## Cierre declarativo R y recetas de webR 0.6.1

El [cotejo de dependencias R](docs/dependencias-r-apk-0.2.0.json) verifica 55/55 MD5 del índice PACKAGES, SHA256 de binarios y candidatos fuente y coincidencia de versiones en DESCRIPTION. Para los 55, el índice, DESCRIPTION binario y candidato fuente coinciden en Depends, Imports, LinkingTo, Suggests, Enhances y License (comparación normalizada de dependencias). Se revisan 283 declaraciones fuertes: 270 de ejecución (Depends/Imports, incluyendo R 4.6.0) y 13 LinkingTo. Las 270 se satisfacen por los 55 paquetes (136 referencias), nombre VFS y versión candidata del núcleo (92 referencias, no metadatos runtime), o R 4.6.0 (42 referencias). 6 LinkingTo apuntan a paquetes presentes y 7 a tres dependencias de compilación no empaquetadas como .tgz (cpp11, RcppEigen, progress); estas últimas no implican que falten paquetes necesarios en ejecución. Se detectan 31 paquetes con .so/.wasm/.a y 44 candidatos de aviso binarios. No se afirma presencia de todos los componentes enlazados, ausencia de dependencias dinámicas ni correspondencia exacta de código fuente.

[Candidatos de compilación R](docs/candidatos-compilacion-r-0.2.0.json): cpp11 0.5.5, RcppEigen 0.3.4.0.2, progress 1.2.3 y dependencia transitiva de progress prettyunits 1.2.0. Elegidos por última revisión DESCRIPTION del espejo CRAN anterior a primera fecha Built observada que requiere cada uno; satisfacen restricciones conocidas, no prueba de versiones de compilación originales. La recuperación de archivos candidatos se inició en CI privada 50232890417.

[Recetas webR](docs/recetas-webr-0.6.1.json): se cotejó el SHA256 del archivo fuente v0.6.1 recuperado y seis blobs Git declarados de la revisión oficial 8fc4ecf3f7526dfc30c4c1780796e3b293b334ee (R/R-VERSION, R/Makefile, Dockerfile, libs/Makefile, patches/R-4.6.0/series, configure), todos coinciden. 46 recetas con hashes de archivos/declaraciones; seis grupos con 21 parches en listas series, todos presentes. Incluye recetas opcionales, Emscripten ports, URLs variables y herramienta Docker base ghcr.io/r-wasm/flang-wasm:main y Rust nightly, no fijadas a digest o versión inmutable en el Dockerfile. No asumir compilación exacta por etiqueta, ni que todos los opcionales estén en binario. Se inició recuperación de pcre2 10.39 y xz 5.2.5 (default), gdal 3.8.1, proj 9.2.0 y udunits 2.2.28 (rutas VFS observadas), candidatos por receta, no prueba de enlace.

LLVM: tercer intento privado 50231816349 por Git, commit y árbol pasaron comprobación pero cat-file de libcxx/LICENSE.TXT no coincidió con blob esperado. No se aceptó ninguna fuente completa. Se inicia diagnóstico separado 50232890367 para preservar árbol, objeto anunciado, hash calculado y bytes observados de los cinco objetos; no se relajan las verificaciones ni se publica la APK.


### Resultados de recuperación y diagnóstico

CI privada 50232890417 success en ambos conjuntos. [Cuatro candidatos R](docs/evidencia-compilacion-r-0.2.0.json) y [cinco candidatos webR](docs/evidencia-compilacion-webr-0.2.0.json) recuperados, nueve hashes SHA256 y tamaños revalidados después de descargar los ZIP privados (retención temporal de 30 días); 5 y 27 archivos candidatos de aviso respectivamente. Esto añade cobertura de versiones candidatas, no prueba de uso exacto ni de fuente correspondiente completa.

[Diagnóstico LLVM](docs/diagnostico-llvm-0.2.0.json) CI 50232890367 failure, artefacto privado 17197264286 descargado. La revisión y árbol registrados coinciden y los cinco objetos observados se recalcularon localmente (SHA256, tamaño, Git blob SHA1). Los cinco digests coinciden con los esperados. Sin embargo la primera fila del registro del runner tiene matches=false, aunque los tres hashes escritos son iguales; el status del runner es failure. Se preserva el campo original y se añade revisión independiente sin ocultar la inconsistencia. No afirmar que el tar completo LLVM se recuperó o que los intentos anteriores fueron exitosos. Reintentar archivo completo con diagnóstico explícito de hashes.


### Siguiente tanda de recetas webR y LLVM
Las CI públicas de 328P (50233008070 y 50233162230) finalizaron correctamente. Se inicia recuperación de ocho candidatos opcionales por recetas webR 0.6.1: cairo 1.14.12, pixman 0.38.4, fontconfig 2.15.0, glib 2.56.4, pango 1.40.14, curl 8.14.1, OpenSSL 3.5.1 y nghttp2 1.65.0. Versiones de recetas no son prueba de inclusión o de código fuente correspondiente. CI privada 50234660679 pendiente. LLVM: después del diagnóstico 328P, se reintenta archivo completo con Git, comprobación de commit y árbol, y cotejo por cada objeto del SHA declarado por árbol, cálculo Python, git hash-object y esperado. Ningún desajuste se ignora. Tres fixtures locales correctos. CI privada 50234660608 pendiente. No se ha publicado APK de producción.

CI privada 50234660679 success, [ocho fuentes candidatas webR de gráficos/red](docs/fuentes-webr-graficos-red-0.2.0.json) recuperadas (8/8) y 25 candidatos de aviso. Artefacto 17199126399 descargado y cada SHA256 y tamaño revalidado, retención 30 días. Se acumulan 13 recetas de bibliotecas webR con candidatos fuente recuperados en 328P/328Q; no se afirma que estén enlazadas ni que se trate de código correspondiente exacto. LLVM pendiente.
