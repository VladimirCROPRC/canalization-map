import json
from collections import Counter
from pathlib import Path

import fiona
from fiona.transform import transform_geom

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "upload" / "BSCI_Canalization.TAB"
OUTPUT = ROOT / "dist" / "canalization.geojson"

features = []
types = Counter()
with fiona.open(SOURCE) as source:
    source_crs = source.crs_wkt or source.crs
    for item in source:
        geometry = item["geometry"]
        if geometry is None:
            continue
        properties = dict(item["properties"])
        properties["Type"] = (properties.get("Type") or "").strip() or "Nespecificat"
        properties["Lungime"] = properties.get("Lungime") or 0
        types[properties["Type"]] += 1
        transformed = transform_geom(source_crs, "EPSG:4326", geometry)
        features.append({
            "type": "Feature",
            "id": item.id,
            "properties": properties,
            "geometry": transformed.__geo_interface__,
        })

collection = {
    "type": "FeatureCollection",
    "name": "BSCI_Canalization",
    "crs_source": "EPSG:32635",
    "features": features,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(collection, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(json.dumps({"features": len(features), "types": types.most_common(), "bytes": OUTPUT.stat().st_size}, ensure_ascii=False))
