import json, math, re, shutil
from collections import Counter
from pathlib import Path
import fiona
from fiona.transform import transform_geom

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/"mapinfo-extracted"
DATA=ROOT/"dist"/"layers"
ROMANIA=(19.0,42.0,30.5,49.0)

def safe_name(v):
    return (re.sub(r"[^a-z0-9]+","-",v.lower()).strip("-")[:72] or "layer")

def points(c):
    if not isinstance(c,(list,tuple)): return
    if len(c)>=2 and all(isinstance(v,(int,float)) for v in c[:2]):
        yield float(c[0]),float(c[1]); return
    for item in c: yield from points(item)

def in_romania(g):
    pts=[p for p in points(g.get("coordinates")) if all(math.isfinite(v) for v in p)]
    if not pts:return False
    xs=[p[0] for p in pts];ys=[p[1] for p in pts]
    return not(max(xs)<ROMANIA[0] or max(ys)<ROMANIA[1] or min(xs)>ROMANIA[2] or min(ys)>ROMANIA[3])

def normalize(v):
    return v if v is None or isinstance(v,(str,int,float,bool)) else str(v)

def main():
    if DATA.exists():shutil.rmtree(DATA)
    DATA.mkdir(parents=True)
    layers=[];errors=[];used=Counter()
    for tab in sorted(SOURCE.rglob("*"),key=lambda p:str(p).lower()):
        if tab.suffix.lower()!=".tab" or "template" in {p.lower() for p in tab.parts}:continue
        relative=tab.relative_to(SOURCE)
        group=relative.parts[0].replace("_Layere_MapInfo$","").replace("TTN_","") if len(relative.parts)>1 else "Altele"
        base=safe_name(tab.stem);used[base]+=1
        filename=f"{base}-{used[base]}.geojson" if used[base]>1 else f"{base}.geojson"
        try:
            with fiona.open(tab) as source:
                if not source.crs and not source.crs_wkt:raise ValueError("CRS absent")
                source_count=len(source);features=[];skipped=0;kinds=Counter()
                for item in source:
                    if item["geometry"] is None:skipped+=1;continue
                    try:
                        geom=transform_geom(source.crs_wkt or source.crs,"EPSG:4326",item["geometry"]).__geo_interface__
                        if not geom.get("type") or not in_romania(geom):skipped+=1;continue
                        props={str(k):normalize(v) for k,v in dict(item["properties"]).items() if v not in(None,"")}
                        features.append({"type":"Feature","id":item.id,"properties":props,"geometry":geom});kinds[geom["type"]]+=1
                    except Exception:skipped+=1
                if not features:raise ValueError("Nicio geometrie validă în România")
                target=DATA/filename
                target.write_text(json.dumps({"type":"FeatureCollection","name":tab.stem,"features":features},ensure_ascii=False,separators=(",",":"),allow_nan=False),encoding="utf-8")
                layers.append({"id":filename.removesuffix(".geojson"),"name":tab.stem,"group":group,"file":f"layers/{filename}","features":len(features),"sourceFeatures":source_count,"skipped":skipped,"geometryTypes":dict(kinds),"bytes":target.stat().st_size,"source":str(relative)})
        except Exception as error:errors.append({"source":str(relative),"error":str(error)[:240]})
    manifest={"generatedFrom":"Layere Mapinfo 13.08.2022","layers":layers,"errors":errors,"totals":{"layers":len(layers),"features":sum(x["features"] for x in layers),"skipped":sum(x["skipped"] for x in layers),"bytes":sum(x["bytes"] for x in layers)}}
    (ROOT/"dist"/"layers.json").write_text(json.dumps(manifest,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print(json.dumps({"totals":manifest["totals"],"errors":len(errors)},ensure_ascii=False))


if __name__ == "__main__":
    main()
