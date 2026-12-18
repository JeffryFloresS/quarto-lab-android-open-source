package dev.jeffry.quartolab

import android.app.Application
import com.chaquo.python.android.AndroidPlatform
import com.chaquo.python.Python
import dev.jeffry.quartolab.data.Storage
import dev.jeffry.quartolab.python.PythonKernel

class QLabApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Storage.init(this)
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        // Calienta el intérprete en segundo plano para que la primera celda sea rápida.
        PythonKernel.warmUp(this)
    }
}
