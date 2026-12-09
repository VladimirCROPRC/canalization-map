import json
from pathlib import Path

root = Path(__file__).resolve().parent / "dist"
manifest_path = root / "layers.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

def points(value):
    if not isinstance(value, (list, tuple)):
        return
    if len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
        yield float(value[0]), float(value[1])
        return
    for item in value:
        yield from points(item)

for layer in manifest["layers"]:
    if "parts" in layer:
        continue
    data = json.loads((root / layer["file"]).read_text(encoding="utf-8"))
    coords = []
    for feature in data["features"]:
        coords.extend(points(feature["geometry"].get("coordinates")))
    layer["bounds"] = [
        min(x for x, _ in coords), min(y for _, y in coords),
        max(x for x, _ in coords), max(y for _, y in coords),
    ]

manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"Added bounds to {len(manifest['layers'])} layers")
