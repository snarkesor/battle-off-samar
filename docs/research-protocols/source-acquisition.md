# Research Protocol: Source Acquisition

## Source hierarchy

Apply this hierarchy as a research guideline, not an automatic reliability score. Evaluate each source individually.

1. Contemporaneous primary documents (ship deck logs, action reports signed within days of the battle)
2. Independently corroborating primary documents (a second ship's log covering the same event)
3. Contemporary charts and tactical diagrams
4. Eyewitness accounts (oral histories, letters, memoirs written close to the event)
5. Scholarly historical synthesis
6. Popular histories and secondary summaries

## Priority sources — American

- USS Taffy 3 unit action reports (all ships)
- Individual ship deck logs: escort carriers, destroyers, destroyer escorts
- Commander, Seventh Fleet action report
- Commander, Third Fleet dispatches
- Aircraft action reports
- War diaries

## Priority sources — Japanese

- Center Force action report (Kurita)
- Individual ship records where available (many were lost with the ships)
- Postwar interrogations (USSBS — United States Strategic Bombing Survey)
- Postwar Japanese historical accounts

## Acquisition steps

1. Identify source in secondary literature or archive catalog.
2. Locate archival holding (NARA, Naval History and Heritage Command, Japanese archives).
3. Determine access method: digitized online, microfilm, physical visit, FOIA.
4. Acquire the original document file (PDF, TIFF, JPG).
5. Register immediately in the `documents` table before any processing.
6. Compute and record SHA-256 checksum.
7. Upload to object storage with an immutable key.
8. Record acquisition date, original URL or archive location, and document format.
9. Add bibliographic entry to Zotero for human-facing research library.

## Document naming convention

Storage key format: `documents/<document_id>/<version_type>/<original_filename>`

Where `version_type` is one of:
- `original` — the file as acquired, never modified
- `ocr` — machine-generated OCR text layer
- `corrected` — human-reviewed and corrected transcript
- `annotation` — researcher annotations (separate from the corrected transcript)
- `ai_summary` — AI-generated summary (clearly labeled as derived)

## What not to do

- Do not rename, compress, or modify original files after acquisition.
- Do not store derived versions as the `original`.
- Do not begin extraction before the original is registered and checksummed.
- Do not mark an observation `approved` before human review.
