"""Build a local test repository from the curated catalog, verifying the pinned archives."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

catalog = json.loads((Path(__file__).resolve().parents[1] / "app/src/main/assets/r-packages-curated.json").read_text())
out = Path(sys.argv[1]) / "bin/emscripten/contrib" / catalog["rSeries"]
out.mkdir(parents=True, exist_ok=True)
for p in catalog["packages"]:
    filename = f"{p['name']}_{p['version']}.tgz"
    url = "https://repo.r-wasm.org/bin/emscripten/contrib/" + catalog["rSeries"] + "/" + filename
    with urllib.request.urlopen(url, timeout=20) as response:
        assert response.geturl() == url
        data = response.read(p["size"] + 1)
    assert len(data) == p["size"] and hashlib.sha256(data).hexdigest() == p["sha256"], filename
    (out / filename).write_bytes(data)
(out / "PACKAGES").write_text("\n\n".join(p["index"] for p in catalog["packages"]) + "\n")
print("Tres archivos WASM verificados por SHA-256; índice local preparado.")
