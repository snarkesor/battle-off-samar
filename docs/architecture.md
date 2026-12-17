# Architecture — Battle off Samar Historical Reconstruction System

## Overview

The system has four independent layers. Each layer consumes the one below it. No layer writes back to a lower layer.

```
4. Cinema (future)
       ↑
3. Visualization — Streamlit workbench, Plotly, eventually Unreal
       ↑
2. Reconstruction — navigational engine, uncertainty propagation
       ↑
1. Historical database — observations, vessels, formations, sources (authoritative)
```

## Components

### Historical Database (PostgreSQL + PostGIS)

The authoritative representation of the reconstruction. All other components consume it; none maintain independent copies of historical data.

**Local development:** SQLite (via `DATABASE_URL=sqlite:///./samar_dev.db`)  
**Production:** Supabase-hosted PostgreSQL with PostGIS extension

Core tables:

| Table | Purpose |
|---|---|
| `vessels` | One row per participating ship |
| `formations` | Task groups, squadrons, divisions |
| `formation_members` | Time-dependent vessel membership |
| `sources` | Bibliographic source registry |
| `documents` | Archival document files |
| `document_versions` | Original, OCR, corrected versions (never overwrite) |
| `observations` | Raw historical evidence — the central evidence layer |
| `navigational_states` | Derived vessel positions (always versioned via reconstruction_run_id) |
| `events` | Significant tactical occurrences |
| `event_participants` | Vessels involved in an event |
| `reconstruction_runs` | Versioned reconstruction outputs |

### Navigational Reconstruction Engine (`src/samar/reconstruction/`)

Converts approved observations into probable vessel positions and movement tracks.

Milestone 4 target capabilities:
- Dead reckoning
- Course and speed integration
- Bearing and range constraints
- Relative positioning and formation constraints
- Turning and maneuvering models
- Interpolation between observations
- Uncertainty propagation (geographic radius, not just a confidence label)
- Multiple competing reconstructions where evidence is ambiguous

Output always goes into `navigational_states` with a `reconstruction_run_id`. Previous runs are never deleted.

### Document Ingestion (`src/samar/ingestion/`)

Workflow:
1. Acquire original document → verify SHA-256 checksum
2. Register in `documents` table
3. Upload original to object storage (immutable)
4. Run OCR → store as separate `document_version`
5. AI extraction → structured `observations` with status `pending`
6. Human review → status moves to `approved` or `rejected`

Original files are never overwritten at any stage.

### Object Storage Interface (`src/samar/ingestion/storage.py`)

Provider-agnostic via environment variables. Supports:
- Amazon S3 (`STORAGE_PROVIDER=s3`)
- Cloudflare R2 (`STORAGE_PROVIDER=r2`, set `STORAGE_ENDPOINT_URL`)
- Backblaze B2 (`STORAGE_PROVIDER=b2`, set `STORAGE_ENDPOINT_URL`)

Switching providers requires only environment variable changes.

### Research Workbench (`src/samar/app/`)

Streamlit application. Milestone 5 target:
- Interactive Plotly map with vessel positions and tracks
- Time slider covering the engagement
- Vessel inspection panel
- Source document viewer
- Documented vs. inferred position distinction
- Conflict and uncertainty display

## Data Flow

```
Primary sources
      ↓
Document ingestion (OCR, extraction)
      ↓
Observations (pending → approved via human review)
      ↓
Reconstruction engine
      ↓
Navigational states (versioned, derived)
      ↓
Streamlit workbench (read-only consumer)
```

## Evidence Classification

Every observation carries a classification (from spec §2.3):

| Level | Meaning |
|---|---|
| 1 | Directly documented historical fact |
| 2 | Calculated or reconstructed value |
| 3 | Analytical interpretation |
| 4 | Speculative or cinematic assumption |

These are never silently conflated. The visualization layer displays which level applies.

## Coordinate and Time Conventions

- All geographic coordinates stored as decimal degrees (WGS84)
- Original coordinate notation preserved alongside normalized values
- All timestamps stored in UTC; original notation preserved
- Bearing: true north unless otherwise noted; original preserved
- Speed: knots unless otherwise noted; original units preserved
- Chart datum assumptions documented in `coordinate_notes` fields

See ADR-002 for coordinate normalization decisions.

## Technology Stack

| Component | Technology |
|---|---|
| Source control | GitHub |
| Primary coding agent | OpenAI Codex |
| Language | Python 3.11+ |
| ORM and migrations | SQLAlchemy 2 + Alembic |
| Local development DB | SQLite |
| Production DB | PostgreSQL 16 + PostGIS 3.4 (Supabase) |
| Object storage | S3-compatible (boto3) |
| Application | Streamlit |
| Visualization | Plotly |
| Testing | pytest |
| Deployment | Docker |
