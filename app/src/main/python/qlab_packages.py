"""Curated pure-Python wheels. No pip, native wheels or arbitrary URLs."""
import hashlib
import importlib
import importlib.metadata
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import ssl
import stat
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

CATALOG = {
    "mpmath": ("1.3.0", "a0b2b9fe80bbcd81a6647ff13108738cfb482d481d826cc0e02f5b35e5c88d2c", ()),
    "sympy": ("1.14.0", "e091cc3e99d2141a0ba2847328f5479b05d94a6635cb96148ccb3f34671bd8f5", ("mpmath",)),
}
_ROOT = None
MAX_DOWNLOAD = 10 * 1024 * 1024
MAX_EXPANDED = 80 * 1024 * 1024

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def _download(url, host, limit):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.netloc != host or parts.fragment or parts.query:
        raise ValueError("Origen de descarga no autorizado")
    opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    req = urllib.request.Request(url, headers={"User-Agent": "QuartoLab-Android/curated-packages"})
    with opener.open(req, timeout=15) as response:
        data = bytearray()
        deadline = time.monotonic() + 45
        while True:
            chunk = response.read(65536)
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > limit or time.monotonic() > deadline:
                raise ValueError("Descarga superior al límite")
        return bytes(data)

def _wheel(name):
    version, digest, _ = CATALOG[name]
    filename = f"{name}-{version}-py3-none-any.whl"
    meta = json.loads(_download(f"https://pypi.org/pypi/{name}/{version}/json", "pypi.org", 1024 * 1024))
    candidates = [x for x in meta["urls"] if x["filename"] == filename and not x.get("yanked", False)]
    if len(candidates) != 1 or candidates[0]["digests"]["sha256"] != digest:
        raise ValueError("No coincide el archivo fijado")
    url = candidates[0]["url"]
    if not urllib.parse.urlsplit(url).path.endswith("/" + filename):
        raise ValueError("Nombre de archivo inesperado")
    raw = _download(url, "files.pythonhosted.org", MAX_DOWNLOAD)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("SHA-256 incorrecto")
    return raw

def _extract(raw, target, name, version):
    # No se extraen rutas arbitrarias, extensiones nativas, scripts de arranque ni enlaces.
    allowed = {name, f"{name}-{version}.dist-info"}
    seen = set()
    total = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if len(archive.infolist()) > 16000:
            raise ValueError("Demasiados archivos")
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if (not path.parts or path.is_absolute() or "\\" in info.filename
                or ".." in path.parts
                or path in seen or info.flag_bits & 1):
                raise ValueError("Ruta de wheel no permitida")
            seen.add(path)
            # SymPy includes command-line entry files which a notebook does not need.
            if path.parts[0] not in allowed:
                if name == "sympy" and path.parts[0] in {"isympy.py", f"{name}-{version}.data"}:
                    continue
                raise ValueError("Contenido de wheel no aprobado")
            mode = stat.S_IFMT(info.external_attr >> 16)
            if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError("Tipo de archivo no permitido")
            if path.suffix.lower() in {".so", ".pyd", ".dll", ".dylib", ".pth", ".exe", ".pyc"}:
                raise ValueError("Código nativo o arranque externo no permitido")
            total += info.file_size
            if total > MAX_EXPANDED:
                raise ValueError("Wheel excede el límite de expansión")
            destination = target.joinpath(*path.parts)
            if info.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, destination.open("xb") as out:
                    shutil.copyfileobj(source, out)
    if not (target / name / "__init__.py").is_file():
        raise ValueError("Módulo principal ausente")
    if not (target / f"{name}-{version}.dist-info" / "METADATA").is_file():
        raise ValueError("Metadatos de instalación ausentes")

def _folder(name):
    version, _, _ = CATALOG[name]
    return _ROOT / f"{name}-{version}"

def _activate(name):
    folder = _folder(name)
    marker = folder / ".qlab-verified"
    if marker.is_file() and marker.read_text().strip() == CATALOG[name][1]:
        if str(folder) not in sys.path:
            sys.path.append(str(folder))
        importlib.invalidate_caches()
        return True
    return False

def setup(root):
    global _ROOT
    _ROOT = Path(root)
    _ROOT.mkdir(parents=True, exist_ok=True)
    for name in CATALOG:
        _activate(name)
    return status()

def status():
    rows = {}
    for name, (version, _, _) in CATALOG.items():
        installed = None
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
        rows[name] = {"version": version, "installed": installed,
                      "state": "installed" if installed == version else ("other_version" if installed else "available")}
    return json.dumps(rows)

def _smoke(name):
    if name == "mpmath":
        import mpmath
        if mpmath.sqrt(4) != 2 or mpmath.__version__ != CATALOG[name][0]:
            raise ValueError("Prueba numérica incorrecta")
    elif name == "sympy":
        import sympy
        x = sympy.Symbol("x")
        if sympy.expand((x+1)**2) != x*x+2*x+1 or sympy.__version__ != CATALOG[name][0]:
            raise ValueError("Prueba simbólica incorrecta")

def _install(name):
    if name not in CATALOG:
        raise ValueError("Paquete no aprobado")
    version, digest, dependencies = CATALOG[name]
    existing = json.loads(status())[name]
    if existing["state"] == "installed":
        _smoke(name)
        return
    if existing["state"] == "other_version":
        raise ValueError("Otra versión ya presente; no se sobrescribe")
    for dep in dependencies:
        _install(dep)
    final = _folder(name)
    if final.exists():
        raise ValueError("Instalación incompleta previa: se requiere revisión")
    raw = _wheel(name)
    with tempfile.TemporaryDirectory(prefix="wheel-", dir=_ROOT) as staging:
        dest = Path(staging) / "package"
        dest.mkdir()
        _extract(raw, dest, name, version)
        (dest / ".qlab-verified").write_text(digest)
        os.replace(dest, final)
    try:
        if not _activate(name):
            raise ValueError("No se pudo activar")
        _smoke(name)
    except Exception:
        if str(final) in sys.path:
            sys.path.remove(str(final))
        # No conservar una instalación declarada fallida.
        for key in list(sys.modules):
            if key == name or key.startswith(name + "."):
                del sys.modules[key]
        shutil.rmtree(final)
        importlib.invalidate_caches()
        raise

def install(name):
    if _ROOT is None:
        return json.dumps({"ok": False, "message": "Gestor no inicializado"})
    try:
        _install(name)
        return json.dumps({"ok": True, "message": f"{name}: instalado y prueba de cálculo aprobada."})
    except Exception as exc:
        return json.dumps({"ok": False, "message": f"No se instaló {name}: {type(exc).__name__}. Compruebe Internet o compatibilidad."})
