import argparse
import json
import math
from collections import Counter, OrderedDict
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory

import fiona
from fiona.transform import transform_geom

from build_all_layers import ROMANIA, normalize, points, safe_name


ROOT = Path(__file__).resolve().parent / "dist"
PREFIX = '{"type":"FeatureCollection","features":['


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def union(bounds, other):
    if bounds is None:
        return other
    return [min(bounds[0], other[0]), min(bounds[1], other[1]),
            max(bounds[2], other[2]), max(bounds[3], other[3])]


def import_layer(tab, output):
    layer_id = "optix-" + safe_name(tab.stem)
    parts = {}
    handles = OrderedDict()
    geometry_types = Counter()
    layer_bounds = None
    tile_counts = Counter()

    try:
        with fiona.open(tab) as source:
            if not source.crs:
                raise ValueError(f"{tab.name}: CRS absent")
            source_count = len(source)
            for batch in batched((item for item in source if item.geometry), 2048):
                geometries = transform_geom(source.crs, "EPSG:4326", (item.geometry for item in batch))
                for item, geometry in zip(batch, geometries, strict=True):
                    if geometry is None:
                        continue
                    geom = geometry.__geo_interface__
                    coords = list(points(geom.get("coordinates")))
                    if not coords or any(not (-180 <= x <= 180 and -90 <= y <= 90) for x, y in coords):
                        continue
                    xs, ys = zip(*coords)
                    bounds = [min(xs), min(ys), max(xs), max(ys)]
                    if (bounds[2] < ROMANIA[0] or bounds[3] < ROMANIA[1]
                            or bounds[0] > ROMANIA[2] or bounds[1] > ROMANIA[3]):
                        continue
                    tile = (math.floor(bounds[0] * 2), math.floor(bounds[1] * 2))
                    part_number = tile_counts[tile] // 10000
                    tile_counts[tile] += 1
                    filename = f"{layer_id}-{tile[0]}-{tile[1]}-{part_number}.geojson"
                    path = output / filename
                    part = parts.setdefault(filename, {"file": f"layers/{filename}", "bounds": None, "features": 0})
                    handle = handles.pop(filename, None)
                    if handle is None:
                        if len(handles) >= 48:
                            handles.popitem(last=False)[1].close()
                        handle = path.open("a", encoding="utf-8")
                    handles[filename] = handle
                    handle.write("," if part["features"] else PREFIX)
                    properties = {key: normalize(value) for key, value in item.properties.items()
                                  if value not in (None, "")}
                    handle.write(encode({"type": "Feature", "id": item.id,
                                         "properties": properties, "geometry": geom}))
                    part["bounds"] = union(part["bounds"], bounds)
                    part["features"] += 1
                    geometry_types[geom["type"]] += 1
                    layer_bounds = union(layer_bounds, bounds)
    finally:
        for handle in handles.values():
            handle.close()

    if not parts:
        raise ValueError(f"{tab.name}: nicio geometrie validă pentru hartă")
    byte_count = 0
    for filename in sorted(parts):
        path = output / filename
        with path.open("a", encoding="utf-8") as handle:
            handle.write("]}")
        byte_count += path.stat().st_size
    count = sum(geometry_types.values())
    print(f"{tab.stem}: {count:,} / {source_count:,} obiecte", flush=True)
    return {"id": layer_id, "name": tab.stem, "group": "Optix",
            "parts": [parts[name] for name in sorted(parts)],
            "features": count, "sourceFeatures": source_count, "skipped": source_count - count,
            "geometryTypes": geometry_types, "bytes": byte_count, "source": f"Optix/{tab.name}",
            "bounds": layer_bounds}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="Folder containing the MapInfo TAB tables")
    args = parser.parse_args()
    tables = sorted(path for path in args.source.iterdir() if path.suffix.lower() == ".tab")
    if not tables or len({safe_name(path.stem) for path in tables}) != len(tables):
        parser.error("Provide at least one table and use unique table names.")
    manifest_path = ROOT / "layers.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    old_parts = {part["file"] for layer in manifest["layers"] if layer["group"] == "Optix"
                 for part in layer["parts"]}

    with TemporaryDirectory(dir=ROOT.parent) as temp:
        work = Path(temp)
        optix = [import_layer(table, work) for table in tables]
        layers = optix + [layer for layer in manifest["layers"] if layer["group"] != "Optix"]
        manifest["layers"] = layers
        manifest["totals"] = {"layers": len(layers), **{
            key: sum(layer[key] for layer in layers) for key in ("features", "skipped", "bytes")
        }}
        temp_manifest = work / "layers.json"
        temp_manifest.write_text(encode(manifest), encoding="utf-8")
        new_parts = {part["file"] for layer in optix for part in layer["parts"]}
        for part in sorted(new_parts):
            (work / Path(part).name).replace(ROOT / part)
        temp_manifest.replace(manifest_path)
        for part in old_parts - new_parts:
            (ROOT / part).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
