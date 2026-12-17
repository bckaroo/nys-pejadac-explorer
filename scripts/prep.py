#!/usr/bin/env python3
"""Build processed layers for the NYS PEJA/DAC Explorer.

Inputs (data/): dac_raw.geojson, peja_raw.geojson, counties.geojson,
                cousub.zip, place.zip
Outputs (data/processed/): dac.geojson, peja.geojson, counties.geojson,
                boroughs.geojson, municipal.geojson, stats.json
Plus data/lookup/ pickles for fast server-side point queries.
"""
import json, os, pickle
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
OUT = os.path.join(DATA, "processed")
LOOK = os.path.join(DATA, "lookup")
os.makedirs(OUT, exist_ok=True)
os.makedirs(LOOK, exist_ok=True)

BOROUGHS = {
    "36005": "Bronx", "36047": "Brooklyn", "36061": "Manhattan",
    "36081": "Queens", "36085": "Staten Island",
}

DAC_KEEP = [
    "geoid", "dac_designation", "county", "city_town", "nyc_region",
    "population_count", "household_count", "percentile_rank_combined",
    "burden_score_percentile", "vulnerability_score_percentile",
    "burden_score", "vulnerability_score", "household_low_count_flag",
    "days_above_90_degrees_2050", "low_vegetative_cover",
    "inland_flooding_risk", "coastal_flooding_storm_risk",
    "lmi_80_ami", "lmi_poverty_federal", "latino_percent", "asian_percent",
    "black_african_american_percent", "english_proficiency",
    "rent_percent_income", "age_over_65", "households_disabled",
    "asthma_ed_rate", "low_birth_weight", "home_energy_affordability",
    "internet_access", "premature_deaths", "homes_built_before_1960",
    "remediation_sites", "power_generation_facilities", "traffic_number_vehicles",
]

print("loading DAC tracts…")
dac = gpd.read_file(os.path.join(DATA, "dac_raw.geojson"))
dac = dac.to_crs(4326)
keep = [c for c in DAC_KEEP if c in dac.columns]
dac = dac[keep + ["geometry"]].copy()
dac["dac"] = (dac["dac_designation"].str.contains("Designated as DAC", na=False)
              & ~dac["dac_designation"].str.contains("Not", na=False))
dac["tract"] = dac["geoid"]
for c in ["percentile_rank_combined", "burden_score_percentile",
          "vulnerability_score_percentile", "lmi_80_ami", "english_proficiency",
          "latino_percent", "asian_percent", "rent_percent_income"]:
    if c in dac.columns:
        dac[c] = pd.to_numeric(dac[c], errors="coerce")
print(f"  {len(dac)} tracts, {int(dac.dac.sum())} designated DAC")

print("loading PEJA block groups…")
peja = gpd.read_file(os.path.join(DATA, "peja_raw.geojson")).to_crs(4326)
peja["bg"] = peja["GEOID_DATA"].str.replace("15000US", "", regex=False)
peja = peja[["bg", "PEJA", "BPOVRATE", "MINPOPRATE", "MINPOPCOUNT", "geometry"]].copy()
peja = peja.rename(columns={"PEJA": "peja", "BPOVRATE": "poverty_rate",
                            "MINPOPRATE": "minority_pct", "MINPOPCOUNT": "minority_pop"})
print(f"  {len(peja)} designated PEJA block groups")

print("linking PEJA block groups to DAC tracts…")
rep = peja.geometry.representative_point()
peja_pts = gpd.GeoDataFrame(peja.drop(columns="geometry"), geometry=rep, crs=4326)
joined = gpd.sjoin(peja_pts, dac[["tract", "dac", "county", "city_town", "geometry"]],
                   how="left", predicate="within")
joined = joined[~joined.index.duplicated(keep="first")]
peja = peja.merge(
    joined[["bg", "tract", "dac", "county", "city_town"]].rename(
        columns={"dac": "dac_tract"}),
    on="bg", how="left")
# a PEJA BG not falling inside a DAC tract polygon (different vintages) is a gap
peja["dac_tract"] = peja["dac_tract"].fillna(False).astype(bool)
peja["gap"] = ~peja["dac_tract"]
print(f"  PEJA in DAC tract: {int(peja.dac_tract.sum())}")
print(f"  PEJA but NOT in a DAC tract (gap): {int(peja.gap.sum())}")

print("building boundary layers…")
counties = gpd.read_file(os.path.join(DATA, "counties.geojson")).to_crs(4326)
counties = counties[["GEOID", "NAME", "geometry"]].rename(
    columns={"GEOID": "geoid", "NAME": "name"})
counties["kind"] = counties["geoid"].map(lambda g: "Borough" if g in BOROUGHS else "County")
counties["borough"] = counties["geoid"].map(BOROUGHS)

boroughs = counties[counties["geoid"].isin(BOROUGHS)].copy()
boroughs["name"] = boroughs["geoid"].map(BOROUGHS)
boroughs = boroughs[["geoid", "name", "geometry"]]

cousub = gpd.read_file(os.path.join(DATA, "cousub.zip")).to_crs(4326)
cousub = cousub[cousub["STATEFP"] == "36"]
_CS = {"43": "Town", "25": "City", "21": "Borough", "86": "Community"}
cousub["kind"] = cousub["LSAD"].map(_CS).fillna("Town")
cousub = cousub.rename(columns={"NAME": "name", "GEOID": "geoid",
                                "NAMELSAD": "label", "COUNTYFP": "countyfp"})
cousub = cousub[["geoid", "name", "label", "kind", "geometry"]]

place = gpd.read_file(os.path.join(DATA, "place.zip")).to_crs(4326)
place = place[place["STATEFP"] == "36"]
_PL = {"25": "City", "47": "Village", "57": "Hamlet (CDP)"}
place["kind"] = place["LSAD"].map(_PL).fillna("Community")
place = place.rename(columns={"NAME": "name", "GEOID": "geoid",
                              "NAMELSAD": "label"})
place = place[["geoid", "name", "label", "kind", "geometry"]]

municipal = gpd.GeoDataFrame(pd.concat([cousub, place], ignore_index=True), crs=4326)
_rep = municipal.geometry.representative_point()
_muni_pts = gpd.GeoDataFrame(municipal.drop(columns="geometry"), geometry=_rep, crs=4326)
_cj = gpd.sjoin(_muni_pts, counties[["name", "geometry"]].rename(columns={"name": "county"}),
                how="left", predicate="within")
_cj = _cj[~_cj.index.duplicated(keep="first")]
municipal = municipal.merge(_cj[["geoid", "county"]], on="geoid", how="left")
print(f"  {len(counties)} counties, {len(municipal)} municipal units "
      f"({municipal.kind.value_counts().to_dict()})")

def write(gdf, name, simplify=0.0):
    g = gdf.copy()
    if simplify:
        g["geometry"] = g.geometry.simplify(simplify, preserve_topology=True)
    path = os.path.join(OUT, name)
    g.to_file(path, driver="GeoJSON")
    print(f"  wrote {name} ({os.path.getsize(path)//1024} KB)")

print("writing web layers…")
write(dac, "dac.geojson", 0.0008)
write(peja, "peja.geojson", 0.0006)
write(counties, "counties.geojson", 0.001)
write(boroughs, "boroughs.geojson", 0.0005)
write(municipal, "municipal.geojson", 0.0008)

print("writing server lookup tables…")
with open(os.path.join(LOOK, "dac.pkl"), "wb") as f:
    pickle.dump(gpd.GeoDataFrame(dac).to_crs(3857), f)
with open(os.path.join(LOOK, "peja.pkl"), "wb") as f:
    pickle.dump(gpd.GeoDataFrame(peja).to_crs(3857), f)
with open(os.path.join(LOOK, "municipal.pkl"), "wb") as f:
    pickle.dump(gpd.GeoDataFrame(municipal).to_crs(3857), f)

stats = {
    "dac_tracts_total": int(len(dac)),
    "dac_tracts_designated": int(dac.dac.sum()),
    "peja_blockgroups_total": int(len(peja)),
    "peja_in_dac_tract": int(peja.dac_tract.sum()),
    "peja_not_in_dac_tract": int(peja.gap.sum()),
    "generated_from": {
        "dac": "NYS Final Disadvantaged Communities 2023 (data.ny.gov 2e6c-s6fp)",
        "peja": "DEC Potential Environmental Justice Areas, 2020 update (2014-2018 ACS, 2010 block groups)",
        "boundaries": "US Census TIGER 2023 cartographic boundaries",
    },
}
with open(os.path.join(OUT, "stats.json"), "w") as f:
    json.dump(stats, f, indent=2)
print(json.dumps(stats, indent=2))
