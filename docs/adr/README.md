# Architectural Decision Records

Each ADR documents a consequential design decision: what was decided, why, and what alternatives were considered.

ADRs are numbered sequentially and never deleted. Superseded decisions are marked with a link to the successor ADR.

## Template

```markdown
# ADR-NNN: Title

**Date:** YYYY-MM-DD  
**Status:** Proposed | Accepted | Superseded by ADR-NNN

## Context

What situation or constraint prompted this decision?

## Decision

What was decided?

## Consequences

What does this enable or constrain going forward?

## Alternatives considered

What other options were evaluated and why were they rejected?
```

## Index

| ADR | Title | Status |
|---|---|---|
| [ADR-001](adr-001-database-platform.md) | Database platform: PostgreSQL + PostGIS | Accepted |
| [ADR-002](adr-002-coordinate-normalization.md) | Coordinate and time normalization | Accepted |
| [ADR-003](adr-003-object-storage-interface.md) | Interchangeable object storage interface | Accepted |
| [ADR-004](adr-004-observation-immutability.md) | Observation immutability and correction workflow | Accepted |
| [ADR-005](adr-005-time-and-coordinate-conventions.md) | Time and coordinate conventions for historical sources | Proposed |
