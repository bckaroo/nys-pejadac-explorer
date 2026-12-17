#!/usr/bin/env python3
"""Build the static GitHub Pages version in docs/.

Geometry is simplified with mapshaper so that shared borders between adjacent
census units stay identical — plain shapely `simplify()` thins each polygon
independently and produces slivers and gaps along every shared edge.

Coordinates are rounded inside mapshaper (precision=0.00001, ~1 m), which is
also topology-safe.
"""
import json, os, subprocess, tempfile
import geopandas as gpd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")
DOCS = os.path.join(BASE, "docs")
OUT = os.path.join(DOCS, "data")
os.makedirs(OUT, exist_ok=True)

DAC_FIELDS = ["geoid", "tract", "dac", "dac_designation", "county", "city_town",
              "population_count", "percentile_rank_combined",
              "burden_score_percentile", "vulnerability_score_percentile",
              "days_above_90_degrees_2050", "low_vegetative_cover", "lmi_80_ami",
              "latino_percent", "asian_percent", "english_proficiency",
              "rent_percent_income", "inland_flooding_risk",
              "coastal_flooding_storm_risk"]
PEJA_FIELDS = ["bg", "peja", "minority_pct", "poverty_rate", "minority_pop",
               "dac_tract", "gap", "tract", "county", "city_town"]
MUNI_FIELDS = ["name", "kind", "label", "county", "geoid"]
CTY_FIELDS = ["name", "geoid", "kind", "borough"]


def simplify(src, name, fields, pct):
    """Trim attributes, then let mapshaper simplify topology-aware."""
    g = gpd.read_file(src).to_crs(4326)
    cols = [c for c in fields if c in g.columns]
    g = g[cols + ["geometry"]]
    with tempfile.TemporaryDirectory() as td:
        raw = os.path.join(td, "in.geojson")
        simp = os.path.join(td, "out.geojson")
        with open(raw, "w") as fh:
            fh.write(g.to_json())
        subprocess.run(
            ["npx", "--yes", "mapshaper", raw,
             "-simplify", pct, "keep-shapes",
             "-o", simp, "format=geojson", "precision=0.00001"],
            check=True, capture_output=True, text=True)
        with open(simp) as fh:
            data = json.load(fh)
    for f in data["features"]:
        p = f["properties"]
        f["properties"] = {k: (round(v, 4) if isinstance(v, float) else v)
                           for k, v in p.items() if k in cols}
    path = os.path.join(OUT, name)
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print(f"  {name}: {len(data['features'])} features, {os.path.getsize(path)/1e6:.2f} MB")


print("building static layers (topology-preserving)…")
simplify(os.path.join(PROC, "peja.geojson"), "peja.geojson", PEJA_FIELDS, "12%")
simplify(os.path.join(PROC, "dac.geojson"), "dac.geojson", DAC_FIELDS, "10%")
simplify(os.path.join(PROC, "municipal.geojson"), "municipal.geojson", MUNI_FIELDS, "35%")
simplify(os.path.join(PROC, "counties.geojson"), "counties.geojson", CTY_FIELDS, "60%")
simplify(os.path.join(PROC, "boroughs.geojson"), "boroughs.geojson", ["name", "geoid"], "70%")

with open(os.path.join(PROC, "stats.json")) as f:
    stats = json.load(f)
peja = gpd.read_file(os.path.join(PROC, "peja.geojson"))
g = peja.groupby(peja["county"].fillna("Unknown")).agg(peja=("bg", "size"), gap=("gap", "sum")).reset_index()
g["in_dac"] = g["peja"] - g["gap"]
g = g.sort_values("gap", ascending=False)
stats["gap_by_county"] = g.head(25).to_dict(orient="records")
with open(os.path.join(OUT, "stats.json"), "w") as f:
    json.dump(stats, f)

total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
print(f"total payload: {total/1e6:.2f} MB")
