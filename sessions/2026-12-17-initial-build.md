# 2026-12-17 — Initial build: NYS PEJA / DAC Explorer

**Objective:** map-based screener so any NY site can be checked for PEJA vs DAC status in seconds, after discovering that 70-02 34th Ave, Jackson Heights is a PEJA but not a DAC tract.

## Built
- `scripts/prep.py` — normalizes DAC tracts (data.ny.gov 2e6c-s6fp, 4,918 tracts / 1,736 designated), DEC PEJA block groups (6,732, 2020 update on 2010 geography), TIGER counties/cousub/places; links PEJA→DAC by representative point; writes web GeoJSON + lookup pickles.
- `app/main.py` — FastAPI: `/api/lookup`, `/api/stats` (incl. gap by county), `/api/geocode`, `/api/layers/*`.
- `app/static/index.html` — Leaflet UI: address search, click-to-identify, gap colouring, layer toggles, tract scorecard, county rollup.
- Running on 127.0.0.1:3050 (dev range).

## Findings
- 2,462 of 6,732 PEJA block groups statewide (36.6%) sit outside every DAC tract.
- Queens: 789 of 1,270 (62%). Kings: 648 of 1,432 (45%). Nassau 177/314 (56%). Bronx only 79/1,029 (8%).
- Site check: 70-02 34th Ave → PEJA yes (BG 360810291002, 88.1% minority), DAC no (tract 36081029100; burden 77th pct, vulnerability 62nd pct).

## Constraints / caveats
- PEJA uses 2010 block groups; DAC uses 2020 tracts. Cross-vintage linkage is representative-point based.
- CJWG `*_percent` columns are percentile ranks, not shares — UI labels them accordingly.
- Screen only; agencies determine eligibility.

## Next
- Permanent port (3110+) + systemd + Tailscale serve.
- CSV batch screening for portfolios.
- Add NYC EJA and HUD/CDBG overlays; snapshot designation revisions.
