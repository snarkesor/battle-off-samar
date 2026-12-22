# ADR-002: Coordinate and time normalization

**Date:** 2026-12-17  
**Status:** Accepted

## Context

Historical naval documents use inconsistent coordinate formats (degrees-minutes, degrees-minutes-seconds, various notations), time conventions (ship's time, local time, zone time, UTC), and chart datums. Silent conversion loses the original evidence and makes verification impossible.

## Decision

1. All geographic coordinates are normalized to decimal degrees, WGS84.
2. The original coordinate notation is always preserved in a parallel `_original` field.
3. All timestamps are normalized to UTC and stored as `timestamp_utc`.
4. The original timestamp notation is preserved in `original_timestamp_text`.
5. All conversion assumptions are documented in `coordinate_notes` and `timestamp_notes` per observation.
6. Bearings are normalized to true north; originals preserved in `bearing_original`.
7. Speed is normalized to knots; originals preserved in `speed_original`.
8. No source is silently converted. If a conversion assumption is uncertain, it is flagged in the notes field and the confidence score is reduced.

## Consequences

- Every normalized value is independently verifiable from its original
- Conversion errors can be corrected without losing the underlying observation
- The database schema is wider (paired original/normalized fields), but this is necessary for historical rigor
- Downstream code must always handle the case where normalized values are null (original could not be converted)

## Alternatives considered

- **Store only normalized values**: Faster queries but destroys the audit trail; rejected on historical-integrity grounds
- **Store only original values**: Prevents spatial queries and track reconstruction; rejected
