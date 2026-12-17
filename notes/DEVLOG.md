# DEVLOG — NYS PEJADAC Explorer

## 2026-12-17 — Initial build and publication

Built in one session after confirming that 70-02 34th Avenue, Jackson Heights is
a designated PEJA but not a DAC tract.

- Data pipeline (`scripts/prep.py`): DAC 2023 tracts from data.ny.gov (`2e6c-s6fp`),
  DEC PEJA 2020 block groups from the ArcGIS feature service, TIGER 2023 boundaries.
  PEJA→DAC linkage by representative point; 4,270 in DAC tracts, 2,462 outside.
- FastAPI backend with point-in-polygon lookup and a gap-by-county rollup.
- Static build (`docs/`) with client-side point-in-polygon, published to GitHub
  Pages at bckaroo.github.io/nys-pejadac-explorer.
- Published as public repo `bckaroo/nys-pejadac-explorer`, Pages from `/docs` on `master`.

### Defect found and fixed the same day

First static build simplified each census polygon independently with shapely,
so shared borders diverged and rendered as slivers and gaps at zoom 16+.
Replaced with mapshaper topology-preserving simplification; coordinates are
rounded inside the same pass. Verified at zoom 16 in East Harlem and Jackson Heights.

### Known constraints

- PEJA uses 2010 block groups and 2014–2018 ACS; DAC uses 2020 tracts. Cross-vintage
  linkage is representative-point based, so parcels on unit borders are approximate.
- Address search on Pages uses Nominatim because the Census geocoder sends no CORS headers.
- CJWG `*_percent` fields are percentile ranks, not population shares; the UI labels them so.
