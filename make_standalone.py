import json
from pathlib import Path

root = Path(__file__).resolve().parent
html = (root / "dist" / "index.html").read_text(encoding="utf-8")
data = json.loads((root / "dist" / "canalization.geojson").read_text(encoding="utf-8"))
needle = 'fetch("canalization.geojson").then(r=>{if(!r.ok)throw new Error("Data could not be loaded");return r.json()})'
embedded = "Promise.resolve(" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ")"
if needle not in html:
    raise SystemExit("Expected data loader not found")
(root / "BSCI_Canalization_Map.html").write_text(html.replace(needle, embedded), encoding="utf-8")
