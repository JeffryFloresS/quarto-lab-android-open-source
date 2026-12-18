"""Host tests for the curated Python package manager; not an Android runtime test."""
import io
import json
import pathlib
import sys
import tempfile
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app/src/main/python"))
import qlab_packages as q

def wheel(extra=None):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        z.writestr("mpmath/__init__.py", '__version__ = "1.3.0"\ndef sqrt(n): return n**.5\n')
        z.writestr("mpmath-1.3.0.dist-info/METADATA", "Name: mpmath\nVersion: 1.3.0\n")
        if extra:
            z.writestr(extra, "x")
    return stream.getvalue()

def offline():
    with tempfile.TemporaryDirectory() as root:
        q.setup(root)
        q._wheel = lambda name: wheel()
        assert json.loads(q.install("mpmath"))["ok"]
        assert json.loads(q.status())["mpmath"]["state"] == "installed"
        assert not json.loads(q.install("unknown"))["ok"]
        assert json.loads(q.install("mpmath"))["ok"]
        for bad in ("../evil.py", "mpmath/../../evil.py", "mpmath/x.so", "mpmath/evil.pth", "other/__init__.py"):
            with tempfile.TemporaryDirectory() as dest:
                try:
                    q._extract(wheel(bad), pathlib.Path(dest), "mpmath", "1.3.0")
                except ValueError:
                    pass
                else:
                    raise AssertionError(bad)
    print("Pruebas simuladas aprobadas.")

def online():
    with tempfile.TemporaryDirectory() as root:
        q.setup(root)
        result = json.loads(q.install("sympy"))
        print(result)
        assert result["ok"], result
        rows = json.loads(q.status())
        assert all(rows[name]["state"] == "installed" for name in q.CATALOG)
        print(rows)
        # Nuevo proceso sin red: comprobar persistencia de la instalación y carga de ambos módulos.
        import subprocess
        script = "import sys; sys.path.insert(0, sys.argv[1]); import qlab_packages as q; q.setup(sys.argv[2]); import sympy, mpmath; assert sympy.factor(sympy.Symbol('x')**2-1)!=sympy.Symbol('x')**2-1; assert mpmath.sqrt(9)==3"
        subprocess.run([sys.executable, "-S", "-c", script, str(pathlib.Path(q.__file__).parent), root], check=True)
        print("Descarga, huellas, importación y persistencia comprobadas en host.")

if __name__ == "__main__":
    online() if "--online" in sys.argv else offline()
