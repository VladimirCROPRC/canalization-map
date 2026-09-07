import json
from pathlib import Path

root = Path(__file__).resolve().parent / "dist"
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
for layer in manifest["layers"]:
    data = json.loads((root / layer["file"]).read_text(encoding="utf-8"))
    for feature in data["features"]:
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
