"""
Storage interface for document files.

Provider is selected by the STORAGE_PROVIDER environment variable:
  s3  — Amazon S3 (default)
  r2  — Cloudflare R2 (S3-compatible)
  b2  — Backblaze B2 (S3-compatible)

All three use boto3 with an optional STORAGE_ENDPOINT_URL for non-AWS providers.
Swapping providers requires only environment variable changes.
"""

import hashlib
import os
from pathlib import Path

import boto3
from botocore.exceptions import ClientError


class DocumentStorage:
    """
    Provider-agnostic interface for storing and retrieving archival documents.

    Callers use upload_file / download_file / exists / compute_checksum.
    Provider details are entirely internal to this class.
    """

    def __init__(self):
        self.bucket = os.environ["STORAGE_BUCKET"]
        kwargs: dict = {
            "region_name": os.environ.get("STORAGE_REGION", "us-east-1"),
        }
        endpoint = os.environ.get("STORAGE_ENDPOINT_URL")
        if endpoint:
            kwargs["endpoint_url"] = endpoint

        self._client = boto3.client("s3", **kwargs)

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def upload_file(self, local_path: Path | str, storage_key: str) -> str:
        """
        Upload a file to object storage.

        Returns the storage key. Raises on failure.
        Original files must never be overwritten — callers must use
        a unique key (e.g. include the sha256 checksum in the path).
        """
        self._client.upload_file(str(local_path), self.bucket, storage_key)
        return storage_key

    def download_file(self, storage_key: str, local_path: Path | str) -> None:
        """Download a stored file to a local path."""
        self._client.download_file(self.bucket, storage_key, str(local_path))

    def exists(self, storage_key: str) -> bool:
        """Return True if the object exists in storage."""
        try:
            self._client.head_object(Bucket=self.bucket, Key=storage_key)
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "404":
                return False
            raise

    def presigned_url(self, storage_key: str, expires_in: int = 3600) -> str:
        """Return a presigned URL for temporary read access."""
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": storage_key},
            ExpiresIn=expires_in,
        )

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def compute_checksum(file_path: Path | str) -> str:
        """Return the SHA-256 hex digest of a file."""
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def storage_key(document_id: int, version_type: str, filename: str) -> str:
        """
        Build a canonical storage key for a document version.

        Format: documents/<document_id>/<version_type>/<filename>
        """
        return f"documents/{document_id}/{version_type}/{filename}"
