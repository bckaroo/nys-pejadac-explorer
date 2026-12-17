# AGENTS.md — NYS PEJADAC Explorer (PROJ-049)

This repo is tracked in **DevOS** as project **PROJ-049**. Work on it is filed,
claimed and reported through DevOS — see `~/.openclaw/workspace/skills/devos-operator/SKILL.md`.

- Canonical path: `/home/abuck/.openclaw/workspace/projects/nys-ej-explorer`
- Remote: https://github.com/bckaroo/nys-pejadac-explorer
- Live site: https://bckaroo.github.io/nys-pejadac-explorer/ (GitHub Pages, `docs/` on `master`)

## Layout

| Path | Purpose |
|---|---|
| `scripts/prep.py` | Normalize source data → `data/processed/` (full resolution) + lookup pickles |
| `scripts/build_static.py` | Trim + topology-preserving simplify (mapshaper) → `docs/data/` |
| `app/main.py` | FastAPI backend: `/api/lookup`, `/api/stats`, `/api/geocode`, `/api/layers/*` |
| `app/static/` | Server-rendered UI (local dev) |
| `docs/` | Self-contained static build published to Pages |
| `data/` | Raw downloads and processed layers — **not committed** |

## Rules

- Do not simplify census geometry with shapely `simplify()`; it breaks shared
  borders and produces slivers. Use mapshaper (`scripts/build_static.py`).
- `docs/data/*.geojson` is generated. Never hand-edit it; rebuild instead.
- Every change to data or geometry must be re-verified at zoom 16 before push.
- Eligibility calls belong to agencies, not this tool. Keep the screener
  language in the UI honest.
- Commit messages cite the DEV-id when a task exists.
