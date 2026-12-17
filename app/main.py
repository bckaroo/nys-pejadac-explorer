#!/usr/bin/env python3
"""NYS PEJA / DAC Explorer — FastAPI backend.

Point lookup answers, for any coordinate in New York State:
  is this in a DEC Potential Environmental Justice Area?
  is this in a NYS Disadvantaged Community tract?
  which municipality, county and (in NYC) borough?
  and if it is one but not the other, why.
"""
import json, os, pickle
from functools import lru_cache

import geopandas as gpd
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from shapely.geometry import Point

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
PROC = os.path.join(DATA, "processed")
LOOK = os.path.join(DATA, "lookup")

app = FastAPI(title="NYS PEJA / DAC Explorer", version="1.0")

# ---------------------------------------------------------------- data loading
@lru_cache(maxsize=1)
def load_layers():
    def rd(name):
        with open(os.path.join(LOOK, name), "rb") as f:
            return pickle.load(f)
    return {
        "dac": rd("dac.pkl"),
        "peja": rd("peja.pkl"),
        "municipal": rd("municipal.pkl"),
        "counties": gpd.read_file(os.path.join(PROC, "counties.geojson")).to_crs(3857),
        "boroughs": gpd.read_file(os.path.join(PROC, "boroughs.geojson")).to_crs(3857),
    }


def _sindex_cover(gdf, pt):
    """Return the row whose polygon contains pt, or None."""
    if gdf is None or gdf.empty:
        return None
    hits = gdf.sindex.query(pt, predicate="within")
    if len(hits) == 0:
        return None
    return gdf.iloc[int(hits[0])]


def _f(v, nd=1):
    try:
        return round(float(v), nd)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------- endpoints
@app.get("/api/stats")
def stats():
    with open(os.path.join(PROC, "stats.json")) as f:
        base = json.load(f)
    L = load_layers()
    p = L["peja"]
    if "county" in p.columns:
        g = (p.assign(county=p["county"].fillna("Unknown"))
               .groupby("county")
               .agg(peja=("bg", "size"), gap=("gap", "sum"))
               .reset_index())
        g["in_dac"] = g["peja"] - g["gap"]
        g = g.sort_values("gap", ascending=False)
        base["gap_by_county"] = g.head(25).to_dict(orient="records")
    return JSONResponse(base)


@app.get("/api/lookup")
def lookup(lat: float = Query(..., ge=40.3, le=45.3),
           lon: float = Query(..., ge=-80.0, le=-71.4)):
    L = load_layers()
    pt = gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(3857).iloc[0]

    dac_row = _sindex_cover(L["dac"], pt)
    peja_row = _sindex_cover(L["peja"], pt)
    muni_row = _sindex_cover(L["municipal"], pt)
    county_row = _sindex_cover(L["counties"], pt)
    boro_row = _sindex_cover(L["boroughs"], pt)

    dac = None
    if dac_row is not None:
        dac = {
            "tract": str(dac_row["tract"]),
            "designated": bool(dac_row["dac"]),
            "designation_text": dac_row.get("dac_designation"),
            "county": dac_row.get("county"),
            "place": dac_row.get("city_town"),
            "population": _f(dac_row.get("population_count"), 0),
            "percentile_rank_combined": _f(dac_row.get("percentile_rank_combined"), 3),
            "burden_percentile": _f(dac_row.get("burden_score_percentile"), 3),
            "vulnerability_percentile": _f(dac_row.get("vulnerability_score_percentile"), 3),
            "heat_days_2050_pct": _f(dac_row.get("days_above_90_degrees_2050"), 3),
            "low_canopy_pct": _f(dac_row.get("low_vegetative_cover"), 3),
            "lmi_80_ami": _f(dac_row.get("lmi_80_ami")),
            "poverty_federal": _f(dac_row.get("lmi_poverty_federal")),
            # NOTE: the *_percent columns in the CJWG dataset are percentile
            # ranks (0-1), not population shares. Only lmi_80_ami is a share.
            "latino_pctile": _f(dac_row.get("latino_percent"), 3),
            "asian_pctile": _f(dac_row.get("asian_percent"), 3),
            "black_pctile": _f(dac_row.get("black_african_american_percent"), 3),
            "limited_english_pctile": _f(dac_row.get("english_proficiency"), 3),
            "rent_burden_pctile": _f(dac_row.get("rent_percent_income"), 3),
            "age_65_pctile": _f(dac_row.get("age_over_65"), 3),
            "inland_flood_risk": _f(dac_row.get("inland_flooding_risk"), 3),
            "coastal_flood_risk": _f(dac_row.get("coastal_flooding_storm_risk"), 3),
        }

    peja = None
    if peja_row is not None:
        peja = {
            "block_group": str(peja_row["bg"]),
            "designated": True,
            "minority_pct": _f(peja_row.get("minority_pct")),
            "poverty_pct": _f(peja_row.get("poverty_rate")),
            "minority_pop": _f(peja_row.get("minority_pop"), 0),
            "in_dac_tract": bool(peja_row.get("dac_tract")),
        }

    is_peja = peja is not None
    is_dac = bool(dac and dac["designated"])

    if is_peja and is_dac:
        status, verdict = "both", "Designated PEJA and Disadvantaged Community. Clears both location tests."
    elif is_peja and not is_dac:
        status = "peja_only"
        verdict = ("Designated PEJA but NOT a Disadvantaged Community tract. "
                   "This is the gap case: environmental-justice qualified, DAC-qualified no. "
                   "Programs that require DAC specifically will not accept this site.")
    elif is_dac and not is_peja:
        status, verdict = "dac_only", "Designated Disadvantaged Community but not a DEC PEJA block group."
    else:
        status = "neither"
        verdict = "Neither a designated PEJA nor a Disadvantaged Community tract."

    # explain a PEJA-only result with the underlying indicators
    reason = None
    if status == "peja_only" and dac:
        b, v = dac["burden_percentile"], dac["vulnerability_percentile"]
        def ordn(n):
            n = int(round(n))
            return f"{n}{'th' if 10 <= n % 100 <= 20 else {1:'st',2:'nd',3:'rd'}.get(n % 10,'th')}"
        parts = []
        if b is not None:
            parts.append(f"environmental burden {ordn(b*100)} percentile")
        if v is not None:
            parts.append(f"vulnerability {ordn(v*100)} percentile")
        if b is not None and v is not None:
            hi_b, hi_v = b >= 0.75, v >= 0.75
            if hi_b and not hi_v:
                tail = ("High environmental burden without enough socioeconomic vulnerability "
                        "to clear the working group's DAC threshold — a heat-burdened, "
                        "not-low-income profile.")
            elif hi_v and not hi_b:
                tail = ("Socioeconomically vulnerable but below the burden threshold — the "
                        "inverse gap, where a community is poor but not scored as "
                        "environmentally overburdened.")
            else:
                tail = ("Below the designation threshold on both axes, yet the block group is "
                        "a PEJA on the minority criterion. The two designations measure "
                        "different things at different geographies.")
            reason = "Tract scores " + " and ".join(parts) + ". " + tail
        else:
            reason = None

    return {
        "query": {"lat": lat, "lon": lon},
        "status": status,
        "verdict": verdict,
        "reason": reason,
        "peja": peja,
        "dac": dac,
        "municipality": None if muni_row is None else {
            "name": muni_row.get("name"), "kind": muni_row.get("kind"),
            "label": muni_row.get("label"), "county": muni_row.get("county")},
        "county": None if county_row is None else county_row.get("name"),
        "borough": None if boro_row is None else boro_row.get("name"),
    }


@app.get("/api/geocode")
def geocode(q: str = Query(..., min_length=3)):
    url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
    try:
        r = requests.get(url, params={
            "address": q, "benchmark": "Public_AR_Current",
            "vintage": "Current_Current", "format": "json"}, timeout=20)
        d = r.json()
    except Exception as e:
        raise HTTPException(502, f"geocoder unavailable: {e}")
    out = []
    for m in d.get("result", {}).get("addressMatches", [])[:6]:
        c = m["coordinates"]
        out.append({"address": m["matchedAddress"], "lat": c["y"], "lon": c["x"]})
    return {"results": out}


@app.get("/api/layers/{name}")
def layer_file(name: str):
    allowed = {"dac", "peja", "counties", "boroughs", "municipal", "stats"}
    if name not in allowed:
        raise HTTPException(404, "unknown layer")
    ext = "json" if name == "stats" else "geojson"
    # prefer the topology-simplified build that the Pages deployment uses
    for base in (os.path.join(BASE, "docs", "data"), PROC):
        path = os.path.join(base, f"{name}.{ext}")
        if os.path.exists(path):
            return FileResponse(path, media_type="application/geo+json" if ext == "geojson" else "application/json")
    path = os.path.join(PROC, f"{name}.{ext}")
    if not os.path.exists(path):
        raise HTTPException(404, "layer not built")
    return FileResponse(path, media_type="application/geo+json")


@app.get("/healthz")
def healthz():
    return {"ok": True}


app.mount("/", StaticFiles(directory=os.path.join(BASE, "app", "static"), html=True), name="static")
