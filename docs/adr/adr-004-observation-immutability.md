# ADR-004: Observation immutability and correction workflow

**Date:** 2026-12-17  
**Status:** Accepted

## Context

Observations are extracted from primary source documents. Once an observation is approved, it represents historical evidence. Modifying approved rows would destroy the audit trail and could silently corrupt the reconstruction.

## Decision

Approved observations are never modified or deleted. The correction workflow is:

1. Identify the error in an approved observation.
2. Create a new observation row with the corrected values and status `pending`.
3. Set `superseded_by_id` on the original row to point to the new row.
4. The original row's status changes to `superseded`.
5. The human reviewer approves the new row.

Pending observations (not yet approved) may be freely edited or deleted.

The status lifecycle is: `pending` → `extracted` → `under_review` → `approved` | `rejected` | `superseded`

## Consequences

- Full correction history is preserved
- The reconstruction engine always queries for `status = 'approved'` observations only
- Superseded observations remain queryable for audit purposes
- Database rows only grow; no approved row disappears
- Code that writes observations must enforce this rule; the `AGENTS.md` file documents it explicitly

## Alternatives considered

- **Allow in-place edits with a change log**: More complex; a separate row is simpler and more transparent
- **Soft-delete with a `deleted_at` column**: Does not distinguish corrections from deletions; rejected
