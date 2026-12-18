plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("org.jetbrains.kotlin.plugin.serialization")
    id("com.chaquo.python")
}

// Solo la matriz experimental modifica el motor; la edición habitual conserva sus pins.
val experimentalPython = providers.environmentVariable("QLAB_EXPERIMENTAL_PYTHON").orNull
require(experimentalPython == null || experimentalPython in listOf("3.11", "3.12", "3.13", "3.14", "3.15"))
val selectedPython = experimentalPython ?: "3.10"

android {
    namespace = "dev.jeffry.quartolab"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.jeffry.quartolab"
        minSdk = 26
        targetSdk = 35
        versionCode = (System.getenv("VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("VERSION_NAME") ?: "0.1.0"
        buildConfigField("String", "PYTHON_SERIES", "\"$selectedPython\"")
        ndk {
            // Solo ARM64 = APK más ligero (todos los teléfonos modernos).
            // Para probar en emulador x86_64, agrega "x86_64".
            abiFilters += listOf("arm64-v8a")
        }
    }

    signingConfigs {
        // Firma estable para poder actualizar la app sin desinstalar (ver README).
        create("release") {
            val ks = System.getenv("QLAB_KEYSTORE")
            if (ks != null && file(ks).exists()) {
                storeFile = file(ks)
                storePassword = System.getenv("QLAB_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("QLAB_KEY_ALIAS")
                keyPassword = System.getenv("QLAB_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".labtest"
            versionNameSuffix = if (experimentalPython == null) "-labtest" else "-labtest-py$experimentalPython"
        }
        release {
            isMinifyEnabled = false
            val rel = signingConfigs.getByName("release")
            // Sin llave de producción, el APK release queda sin firmar; nunca usar la clave debug.
            signingConfig = if (rel.storeFile != null) rel else null
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true; buildConfig = true }
    androidResources {
        // No comprimir binarios grandes de webR: se leen más rápido desde el APK.
        noCompress += listOf("wasm", "so", "tgz", "gz", "data")
        ignoreAssetsPattern = "!.svn:!.git:!.ds_store:!*.scc:!CVS:!thumbs.db:!picasa.ini:!*~"
    }
    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

androidComponents {
    beforeVariants(selector().withBuildType("release")) { variant ->
        if (experimentalPython != null) variant.enable = false
    }
}

chaquopy {
    defaultConfig {
        // El compilador de pruebas prueba alternativas sin cambiar el perfil habitual.
        version = selectedPython
        System.getenv("QLAB_BUILD_PYTHON")?.let { buildPython(it) }
        pip {
            if (experimentalPython == null) {
                install("numpy==1.23.3")
                install("pandas==1.5.0")
                install("scipy==1.8.1")
                install("matplotlib==3.6.0")
                install("statsmodels==0.14.5")
            } else {
                // Resolución exploratoria, nunca distribuir como una versión estable.
                options("--only-binary=:all:")
                listOf("numpy", "pandas", "scipy", "matplotlib", "statsmodels").forEach { install(it) }
            }
        }
        pyc { src = true; pip = true }
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(composeBom)
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")
    implementation("androidx.navigation:navigation-compose:2.8.5")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.webkit:webkit:1.12.1")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    debugImplementation("androidx.compose.ui:ui-tooling")
}
