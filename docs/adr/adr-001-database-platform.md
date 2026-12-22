# ADR-001: Database platform — PostgreSQL + PostGIS

**Date:** 2026-12-17  
**Status:** Accepted

## Context

The reconstruction requires storing geographic positions, running spatial queries (bearing, range, proximity), and handling time-indexed vessel movement data. The system must run locally during development without cloud dependencies, and in production on a managed platform.

## Decision

Use PostgreSQL 16 with the PostGIS 3.4 extension as the production database, hosted on Supabase. Use SQLite for local development (via SQLAlchemy's unified interface), with the understanding that PostGIS spatial features require PostgreSQL for production use.

## Consequences

- Local development is fast and dependency-free (SQLite, no Docker required for the basic schema)
- Production gains native geospatial types and spatial indexing (PostGIS geometry columns, ST_ functions)
- Supabase provides managed hosting, connection pooling, and a web UI
- SQLAlchemy + GeoAlchemy2 abstracts the database layer for most operations
- Some PostGIS-specific queries will not run against SQLite; integration tests that use spatial operations require Docker

## Alternatives considered

- **MySQL/MariaDB**: Weaker geospatial support; less common in scientific/research contexts
- **MongoDB**: Schema flexibility not needed; relational integrity matters for source traceability
- **SpatiaLite** (SQLite spatial extension): Could use for local development but adds native library dependency and diverges further from production
