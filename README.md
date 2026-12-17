# Battle off Samar — Historical Reconstruction System

A data-driven reconstruction of the Battle off Samar, October 25, 1944.

**Historical evidence first. Reconstruction second. Visualization third. Cinema last.**

---

## What This Is

Project Samar reconstructs the Battle off Samar from primary historical documents — ship deck logs, action reports, war diaries, tactical diagrams, and eyewitness accounts. Every geographic position, ship movement, and tactical event traces directly to a source document and passage.

This is a research and analytical system, not a storytelling product. The goal is a time-indexed, geographically accurate reconstruction that can withstand historical scrutiny.

## What This Is Not

The following are explicitly outside the initial scope:

- Cinematic video production
- Photorealistic 3D modeling
- Voice acting, narration, or sound design
- Real-time rendering
- AI-generated historical scenes

The underlying dataset is designed so these can be built on top of it later, without restructuring the historical database.

---

## Architecture

```
docs/           Architecture decisions, research protocols, schemas
src/samar/
  db/           Database models and schema definitions
  ingestion/    Document acquisition, OCR, and structured extraction
  reconstruction/ Navigational reconstruction engine
  api/          Internal data interface
  app/          Streamlit research workbench
migrations/     Alembic database migrations
tests/          Automated tests
scripts/        Development and maintenance utilities
prompts/        AI extraction and analysis prompts
```

See [`docs/architecture.md`](docs/architecture.md) for a full description.

---

## Development Setup

### Prerequisites

- Python 3.11+
- Docker and Docker Compose (for PostgreSQL/PostGIS locally)
- `git`

### Quick start

```bash
# Clone the repository
git clone https://github.com/<your-username>/battle-off-samar.git
cd battle-off-samar

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL and storage credentials

# Run database migrations
alembic upgrade head

# Start the development application
streamlit run src/samar/app/main.py
```

### Running tests

```bash
pytest
```

---

## Data Model Overview

| Entity | Purpose |
|---|---|
| `vessels` | One record per participating ship |
| `formations` | Task groups, squadrons, divisions |
| `sources` | Bibliographic source registry |
| `documents` | Archival documents and versions |
| `observations` | Raw historical evidence extracted from sources |
| `navigational_states` | Reconstructed vessel positions (derived, versioned) |
| `events` | Significant tactical occurrences |
| `reconstruction_runs` | Versioned reconstruction outputs |

Observations are the authoritative historical evidence layer. Navigational states are always derived from observations and are never edited directly.

---

## Contributing

See [`AGENTS.md`](AGENTS.md) for coding-agent instructions.

All changes go through feature branches. No direct commits to `main`.

---

## Financial Controls

Initial development budget: $750 over ~90 days. See [`docs/financial-controls.md`](docs/financial-controls.md).

Provider-side spending limits must be in place before any AI API key is used in automated workflows.

---

## License

Research and source code are copyright the project owner. Historical source documents remain the property of their originating archives and institutions.
