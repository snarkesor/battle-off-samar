# ADR-003: Interchangeable object storage interface

**Date:** 2026-12-17  
**Status:** Accepted

## Context

Original source documents (PDFs, TIFFs, photographs) must be stored durably outside the database. The project budget is limited and provider costs/features may change over the project lifetime. Vendor lock-in must be avoided.

## Decision

Implement a single `DocumentStorage` class (`src/samar/ingestion/storage.py`) that wraps boto3. Provider selection is controlled entirely by environment variables:

- `STORAGE_PROVIDER`: `s3` | `r2` | `b2`  
- `STORAGE_ENDPOINT_URL`: for non-AWS S3-compatible endpoints  
- `STORAGE_BUCKET`, `STORAGE_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`

No provider-specific code exists outside this class.

## Consequences

- Switching from S3 to Cloudflare R2 or Backblaze B2 requires only environment variable changes
- All file operations go through the interface (upload, download, exists, presigned URL)
- Original files are stored with immutable keys (path includes SHA-256 checksum) to prevent accidental overwrite
- Application code is not coupled to any specific provider

## Alternatives considered

- **Direct boto3 calls throughout the codebase**: Easier initially but couples every file operation to AWS conventions; rejected
- **Abstract base class with separate provider implementations**: Over-engineering for three nearly identical S3-compatible providers; the boto3 endpoint_url parameter handles all three
