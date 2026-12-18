"""Audita presencia de recursos en APK; no ejecuta kernels ni certifica offline."""
import sys, zipfile, pathlib, hashlib
apk=pathlib.Path(sys.argv[1])
with zipfile.ZipFile(apk) as z:
    names=set(z.namelist())
    assert z.testzip() is None, "CRC incorrecto"
    required=["assets/web/webr/R.wasm","assets/web/webr/R.js","assets/web/webr/webr.mjs","assets/web/webr/webr-worker.js","assets/web/webr/VERSION","assets/web/webr-repo/bin/emscripten/contrib/4.6/PACKAGES"]
    for name in required:
        assert name in names and z.getinfo(name).file_size>0,name
    # Los ejemplos entregados al usuario deben estar en el APK, byte por byte.
    source = pathlib.Path(__file__).resolve().parents[1] / "app/src/main"
    for relative in ["assets/examples/paquetes-curados.qmd", "assets/r-packages-curated.json"]:
        expected = (source / relative).read_bytes()
        assert relative in names and z.read(relative) == expected, "Recurso ausente o distinto: " + relative
        print(relative, hashlib.sha256(expected).hexdigest())
    for prefix in ["assets/web/app/","assets/web/webr/vfs/","assets/chaquopy/","lib/arm64-v8a/"]:
        selected=[n for n in names if n.startswith(prefix) and not n.endswith("/")]
        assert selected,prefix
        print(prefix,len(selected),"archivos")
    packages=[n for n in names if n.startswith("assets/web/webr-repo/") and n.endswith(".tgz")]
    assert packages,"Paquetes R ausentes"
    print("Paquetes R:",len(packages))
    print("APK bytes:",apk.stat().st_size)
    print("Inventario estático aprobado; ejecución en dispositivo pendiente.")
