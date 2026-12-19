#!/usr/bin/env python
"""
Document and source registration CLI.

Usage:
  python scripts/ingest.py register-source --title "USS Johnston Action Report" ...
  python scripts/ingest.py register-document --source-id 1 --file /path/to/doc.pdf
  python scripts/ingest.py list-sources
  python scripts/ingest.py list-documents
"""

import os
import sys
from pathlib import Path

# Allow running from project root without installing
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import click
from dotenv import load_dotenv

load_dotenv()

from samar.db.connection import SessionLocal
from samar.db.models import Document, Source
from samar.ingestion.storage import DocumentStorage


@click.group()
def cli():
    """Project Samar document ingestion tools."""
    pass


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------


@cli.command("register-source")
@click.option("--title", required=True, help="Full document title")
@click.option("--organization", default=None, help="Originating organization")
@click.option("--author", default=None, help="Author, if known")
@click.option("--date", default=None, help="Date created (original notation)")
@click.option("--archival-id", default=None, help="Archival identifier (e.g. NARA RG38)")
@click.option(
    "--type",
    "source_type",
    default=None,
    help="Type: deck_log | action_report | war_diary | interrogation | ...",
)
@click.option("--tier", default=None, type=int, help="Hierarchy tier 1-6 (1=contemporaneous primary)")
def register_source(title, organization, author, date, archival_id, source_type, tier):
    """Register a bibliographic source."""
    db = SessionLocal()
    try:
        source = Source(
            title=title,
            originating_organization=organization,
            author=author,
            date_created=date,
            archival_identifier=archival_id,
            source_type=source_type,
            hierarchy_tier=tier,
        )
        db.add(source)
        db.commit()
        click.echo(f"Source registered. ID: {source.id}")
        click.echo(f"  Title: {source.title}")
        if organization:
            click.echo(f"  Organization: {organization}")
        if archival_id:
            click.echo(f"  Archival ID: {archival_id}")
    finally:
        db.close()


@cli.command("list-sources")
def list_sources():
    """List all registered sources."""
    db = SessionLocal()
    try:
        sources = db.query(Source).order_by(Source.id).all()
        if not sources:
            click.echo("No sources registered yet.")
            return
        click.echo(f"{'ID':>4}  {'Tier':>4}  {'Type':<15}  {'Organization':<30}  Title")
        click.echo("-" * 100)
        for s in sources:
            click.echo(
                f"{s.id:>4}  {str(s.hierarchy_tier or ''):>4}  "
                f"{(s.source_type or ''):.<15}  {(s.originating_organization or ''):.<30}  {s.title}"
            )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------


@cli.command("register-document")
@click.option("--source-id", required=True, type=int, help="ID of the parent Source")
@click.option("--file", "file_path", required=True, type=click.Path(exists=True), help="Path to the document file")
@click.option("--title", default=None, help="Document title (optional)")
@click.option("--url", default=None, help="Original URL or archive location")
@click.option("--format", "fmt", default=None, help="File format (inferred from extension if omitted)")
def register_document(source_id, file_path, title, url, fmt):
    """
    Register a document file: compute checksum, record in database, upload to storage.

    The original file is never overwritten. The storage key includes the document ID.
    """
    file_path = Path(file_path)
    inferred_fmt = fmt or file_path.suffix.lstrip(".").lower()

    db = SessionLocal()
    try:
        # Verify source exists
        source = db.query(Source).filter(Source.id == source_id).first()
        if not source:
            click.echo(f"Error: no source with ID {source_id}.", err=True)
            sys.exit(1)

        checksum = DocumentStorage.compute_checksum(file_path)
        click.echo(f"SHA-256: {checksum}")

        doc = Document(
            source_id=source_id,
            title=title or file_path.name,
            original_url=url,
            storage_path=None,  # Set after upload
            document_format=inferred_fmt,
            sha256_checksum=checksum,
            ocr_status="not_started",
        )
        db.add(doc)
        db.flush()  # Get doc.id before upload

        storage_key = DocumentStorage.storage_key(doc.id, "original", file_path.name)

        # Check object storage is configured before uploading
        bucket = os.environ.get("STORAGE_BUCKET")
        if bucket:
            storage = DocumentStorage()
            if storage.exists(storage_key):
                click.echo(
                    f"Error: storage key already exists: {storage_key}\n"
                    "Original files must never be overwritten.",
                    err=True,
                )
                db.rollback()
                sys.exit(1)
            storage.upload_file(file_path, storage_key)
            click.echo(f"Uploaded to: {storage_key}")
        else:
            click.echo("STORAGE_BUCKET not set — skipping upload. Storage path recorded as local path.")
            storage_key = str(file_path.resolve())

        doc.storage_path = storage_key
        db.commit()

        click.echo(f"Document registered. ID: {doc.id}")
        click.echo(f"  Source: [{source_id}] {source.title}")
        click.echo(f"  Format: {inferred_fmt}")
        click.echo(f"  Storage: {storage_key}")
    finally:
        db.close()


@cli.command("list-documents")
def list_documents():
    """List all registered documents."""
    db = SessionLocal()
    try:
        docs = db.query(Document).order_by(Document.id).all()
        if not docs:
            click.echo("No documents registered yet.")
            return
        click.echo(f"{'ID':>4}  {'SrcID':>5}  {'OCR':<12}  {'Fmt':<6}  Title")
        click.echo("-" * 90)
        for d in docs:
            click.echo(
                f"{d.id:>4}  {d.source_id:>5}  {d.ocr_status:<12}  "
                f"{(d.document_format or ''):.<6}  {d.title or ''}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    cli()
