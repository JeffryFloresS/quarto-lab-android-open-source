"""Kernel Python mínimo para Quarto Lab (se ejecuta dentro de la app con Chaquopy).

Mantiene un espacio de nombres persistente entre celdas, captura stdout/stderr,
evalúa la última expresión como Jupyter y recoge figuras de matplotlib como PNG."""
import ast
import base64
import contextlib
import io
import json
import os
import sys
import traceback

_G = {"__name__": "__main__"}
_WORKDIR = None


def setup(workdir, mpl_cache):
    """Llamado desde Kotlin una sola vez al iniciar."""
    global _WORKDIR
    _WORKDIR = workdir
    os.makedirs(workdir, exist_ok=True)
    os.environ["MPLCONFIGDIR"] = mpl_cache
    os.environ["MPLBACKEND"] = "Agg"
    os.chdir(workdir)
    import warnings
    warnings.filterwarnings("ignore", message=".*non-interactive.*")
    return json.dumps({"python": sys.version.split()[0], "cwd": os.getcwd()})


def reset():
    _G.clear()
    _G["__name__"] = "__main__"
    if _WORKDIR:
        os.chdir(_WORKDIR)
    return "{}"


def _display(value, outputs):
    if value is None:
        return
    html = getattr(value, "_repr_html_", None)
    if callable(html):
        try:
            h = html()
            if h:
                outputs.append({"type": "html", "html": h})
                return
        except Exception:
            pass
    outputs.append({"type": "text", "text": repr(value)})


def _collect_figures(outputs):
    plt = sys.modules.get("matplotlib.pyplot")
    if plt is None:
        return
    for num in plt.get_fignums():
        fig = plt.figure(num)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
        outputs.append({"type": "image", "png": base64.b64encode(buf.getvalue()).decode("ascii")})
    plt.close("all")


class _Stream(io.TextIOBase):
    def __init__(self, name, outputs):
        self.name, self.outputs = name, outputs

    def write(self, s):
        if not s:
            return 0
        if self.outputs and self.outputs[-1].get("type") == "stream" and self.outputs[-1].get("name") == self.name:
            self.outputs[-1]["text"] += s
        else:
            self.outputs.append({"type": "stream", "name": self.name, "text": s})
        return len(s)


_MAGIC_NOTES = {
    "pip": "pip no está disponible; consulta Ajustes → Catálogo de paquetes",
    "matplotlib": "no hace falta: las figuras se muestran solas",
}


def _strip_magics(code):
    """Quita magias de IPython/Colab (%pip, !pip, %matplotlib, %%time...) que no aplican sin servidor."""
    notes, lines = [], []
    for line in code.split("\n"):
        s = line.strip()
        if s.startswith(("%", "!")) and line[:1] in "%!":
            word = s.lstrip("%!").split()[0] if s.lstrip("%!") else ""
            notes.append(f"[omitido] {s}  ({_MAGIC_NOTES.get(word, 'magia de IPython no disponible')})")
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines), notes


def run(code):
    outputs = []
    code, notes = _strip_magics(code)
    for n in notes:
        outputs.append({"type": "stream", "name": "stderr", "text": n + "\n"})
    try:
        with contextlib.redirect_stdout(_Stream("stdout", outputs)), contextlib.redirect_stderr(_Stream("stderr", outputs)):
            tree = ast.parse(code, "<celda>", "exec")
            last = None
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                last = ast.Expression(tree.body.pop().value)
            exec(compile(tree, "<celda>", "exec"), _G)
            if last is not None:
                value = eval(compile(last, "<celda>", "eval"), _G)
                _G["_"] = value
                _display(value, outputs)
    except BaseException:  # incluye SystemExit / KeyboardInterrupt
        etype, evalue, tb = sys.exc_info()
        frames = [f for f in traceback.extract_tb(tb) if f.filename == "<celda>"]
        text = "".join(traceback.format_list(frames)) + "".join(traceback.format_exception_only(etype, evalue))
        outputs.append({"type": "error", "text": text.strip()})
    try:
        _collect_figures(outputs)
    except Exception as e:  # pragma: no cover
        outputs.append({"type": "error", "text": f"Error al dibujar figura: {e}"})
    return json.dumps({"outputs": outputs})
