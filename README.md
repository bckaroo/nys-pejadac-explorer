# NYS PEJADAC Explorer

**Live map:** https://bckaroo.github.io/nys-pejadac-explorer/

A map-based screener for New York State that answers one question fast, for any site:

> Is this address in a DEC **Potential Environmental Justice Area**, in a state **Disadvantaged Community** tract, both, or neither — and if it is one but not the other, why?

Built for the case that started this: 70-02 34th Avenue, Jackson Heights is a designated PEJA but **not** a DAC tract. That distinction decides program eligibility, and it is not visible in any single state map.

---

## What it does

- **Click any point** in New York State → returns PEJA status, DAC status, census tract, PEJA block group, municipality, county, and NYC borough.
- **Gap view** — PEJA block groups coloured orange when they fall outside every DAC tract, teal when they fall inside one. 2,462 of 6,732 PEJA block groups statewide are in the orange category.
- **Explanation, not just a flag.** For a PEJA-only site it reports the tract's environmental burden percentile, socioeconomic vulnerability percentile, projected 2050 heat days, and canopy cover — enough to say *why* it missed DAC designation.
- **County rollup** — PEJA block groups outside DAC tracts, ranked. Queens leads at 789 of 1,270 (62%), Kings at 648 of 1,432 (45%).
- **Address search** via the US Census geocoder, plus togglable boundaries: DAC tracts, PEJA, counties, towns, cities, villages, hamlets (CDPs), NYC boroughs.

## Data sources

| Layer | Source | Vintage |
|---|---|---|
| Disadvantaged Communities | NYS Final DAC 2023, data.ny.gov `2e6c-s6fp` (Climate Justice Working Group) | 2023, 2020 census tracts |
| Potential Environmental Justice Areas | DEC PEJA layer, `services6.arcgis.com/DZHaqZm9cxOD4CWM` | 2020 update, 2014–2018 ACS, **2010** block groups |
| Counties, towns, cities, villages, CDPs | US Census TIGER 2023 cartographic boundaries | 2023 |
| NYC boroughs | Derived from counties (coterminous) | 2023 |

## Run it

```bash
cd projects/nys-ej-explorer
python3 scripts/prep.py                 # rebuild layers from data/ (already built)
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 3050
# open http://127.0.0.1:3050
```

`scripts/prep.py` expects raw downloads in `data/`:

```bash
curl -L "https://data.ny.gov/resource/2e6c-s6fp.geojson?\$limit=6000" -o data/dac_raw.geojson
# PEJA: paginate the ArcGIS feature service (see prep.py history / scripts/fetch_peja.py)
curl -L "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_500k.zip" -o data/county.zip
curl -L "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_36_cousub_500k.zip" -o data/cousub.zip
curl -L "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_36_place_500k.zip"   -o data/place.zip
```

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/lookup?lat=&lon=` | Full point-in-polygon result |
| `GET /api/stats` | Statewide counts + gap by county |
| `GET /api/geocode?q=` | Census geocoder proxy |
| `GET /api/layers/{peja\|dac\|counties\|municipal\|boroughs}` | GeoJSON for the map |

## Geometry pipeline

Raw census polygons are ~50 MB. `scripts/build_static.py` simplifies them with **mapshaper** (`-simplify N% keep-shapes`), not shapely, because shapely's `simplify()` thins each polygon independently — shared borders between adjacent census units then diverge and render as slivers and gaps at high zoom. mapshaper preserves shared arcs, so neighbouring units stay edge-matched. Coordinates are rounded inside the same pass (`precision=0.00001`, ~1 m), which is likewise topology-safe.

`npx mapshaper` is required to rebuild the static layers.

## Limitations — read before relying on it

1. **Different geographies.** PEJA is block-group level on 2010 boundaries; DAC is tract level on 2020 boundaries. A PEJA block group's "in DAC" flag is derived from its representative point falling inside a DAC tract polygon. Border cases are approximate.
2. **Absence of a PEJA polygon means "not designated",** not "no data" — the DEC layer contains only designated areas.
3. **Vintages differ.** PEJA reflects 2014–2018 ACS; DAC reflects the 2023 final list. A designation update on either side will change results.
4. **This is a screener, not a determination.** Programs make eligibility calls, not maps. Confirm against agency records and the program's own RFA before committing.
5. Some CJWG fields in the source data are **percentile ranks, not population shares** (`latino_percent`, `asian_percent`, `english_proficiency`, `rent_percent_income`). The UI labels them as percentile ranks. `lmi_80_ami` is a true share.

## Next steps if this becomes a real tool

- Register on a permanent port (3110+) with a systemd unit; serve over Tailscale.
- Add a point-upload mode (CSV of sites → batch results) for portfolio screening.
- Add NYC EJA and HUD/CDBG-designated areas as additional overlays.
- Snapshot each DAC/PEJA revision to track designation drift over time.
