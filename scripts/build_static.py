#!/usr/bin/env python3
"""Build the static GitHub Pages version in docs/.

Trims attributes, rounds coordinates to 5 decimals (~1 m), and writes the
GeoJSON the browser loads directly. No server, no API.
"""
import json, os, shutil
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


def round_coords(obj, nd=5):
    if isinstance(obj, (int, float)):
        return round(obj, nd)
    if isinstance(obj, list):
        return [round_coords(x, nd) for x in obj]
    return obj


def tidy_value(v):
    if isinstance(v, float):
        return round(v, 4)
    return v


def write(src, name, fields):
    g = gpd.read_file(os.path.join(PROC, src)).to_crs(4326)
    cols = [c for c in fields if c in g.columns]
    g = g[cols + ["geometry"]]
    data = json.loads(g.to_json())
    for f in data["features"]:
        props = {k: tidy_value(v) for k, v in f["properties"].items() if k in cols}
        f["properties"] = props
        f["geometry"]["coordinates"] = round_coords(f["geometry"]["coordinates"])
    path = os.path.join(OUT, name)
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print(f"  {name}: {len(data['features'])} features, {os.path.getsize(path)/1e6:.2f} MB")


print("building static layers…")
write("peja.geojson", "peja.geojson", PEJA_FIELDS)
write("dac.geojson", "dac.geojson", DAC_FIELDS)
write("municipal.geojson", "municipal.geojson", MUNI_FIELDS)
write("counties.geojson", "counties.geojson", CTY_FIELDS)
write("boroughs.geojson", "boroughs.geojson", ["name", "geoid"])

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
