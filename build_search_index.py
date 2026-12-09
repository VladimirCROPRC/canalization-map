import argparse
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent / "dist"
parser = argparse.ArgumentParser()
parser.add_argument("--skip-invalid-legacy-layers", action="store_true",
                    help="Report unreadable legacy layers and index the remaining data")
args = parser.parse_args()
manifest = json.loads((root / "layers.json").read_text(encoding="utf-8"))
junction_keys = {"junctionname", "junction_name"}
code_keys = {"sitecode", "siteid", "colocationsitecode"}
name_keys = {"sitename"}

def first_point(value):
    if not isinstance(value, (list, tuple)) or not value:
        return None
    if len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
        return [round(float(value[0]), 7), round(float(value[1]), 7)]
    for item in value:
        point = first_point(item)
        if point:
            return point
    return None

records = []


def layer_features(layer):
    files = layer.get("parts", [layer])
    for part in files:
        try:
            data = json.loads((root / part["file"]).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            if not args.skip_invalid_legacy_layers or "parts" in layer:
                raise
            print(f"Skipped {part['file']}: {error}", file=sys.stderr)
            continue
        yield from data["features"]


for layer in manifest["layers"]:
    for feature in layer_features(layer):
        props = feature.get("properties", {})
        junction = []
        code = []
        name = []
        for key, value in props.items():
            if value in (None, ""):
                continue
            target = key.lower()
            text = str(value).strip()
            if target in junction_keys:
                junction.append(text)
            elif target in code_keys:
                code.append(text)
            elif target in name_keys:
                name.append(text)
        if not junction and not code and not name:
            continue
        point = first_point(feature.get("geometry", {}).get("coordinates"))
        if not point:
            continue
        records.append({
            "l": layer["id"], "f": str(feature.get("id", "")),
            "j": " · ".join(dict.fromkeys(junction)),
            "c": " · ".join(dict.fromkeys(code)),
            "n": " · ".join(dict.fromkeys(name)),
            "p": point,
        })

(root / "search-index.json").write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"Indexed {len(records)} junction/site records")
