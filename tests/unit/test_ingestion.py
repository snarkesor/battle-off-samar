"""
Unit tests for the document ingestion pipeline.

All tests use the in-memory SQLite fixture from tests/conftest.py.
No real API calls. No real storage calls.
"""

import hashlib
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from samar.db.models import Document, Observation, Source
from samar.ingestion.extraction import extract_observations
from samar.ingestion.import_observations import import_observations
from samar.ingestion.storage import DocumentStorage


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_source(db_session) -> Source:
    source = Source(title="USS Johnston Action Report, October 1944")
    db_session.add(source)
    db_session.flush()
    return source


def _make_document(db_session, source: Source) -> Document:
    doc = Document(
        source_id=source.id,
        document_format="pdf",
        sha256_checksum="deadbeef",
        ocr_status="not_started",
    )
    db_session.add(doc)
    db_session.flush()
    return doc


# ---------------------------------------------------------------------------
# compute_checksum
# ---------------------------------------------------------------------------


def test_compute_checksum_correct():
    """compute_checksum returns the correct SHA-256 hex digest."""
    content = b"Battle off Samar, 25 October 1944"
    expected = hashlib.sha256(content).hexdigest()

    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(content)
        tmp_path = Path(f.name)

    try:
        result = DocumentStorage.compute_checksum(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    assert result == expected
    assert len(result) == 64  # SHA-256 hex is always 64 characters


def test_compute_checksum_empty_file():
    """SHA-256 of an empty file is the well-known empty hash."""
    empty_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    with tempfile.NamedTemporaryFile(delete=False) as f:
        tmp_path = Path(f.name)

    try:
        result = DocumentStorage.compute_checksum(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    assert result == empty_hash


# ---------------------------------------------------------------------------
# extract_observations dry_run
# ---------------------------------------------------------------------------


def test_extract_observations_dry_run_returns_list():
    """dry_run=True returns a non-empty list without calling the OpenAI API."""
    result = extract_observations("some document text", document_id=1, dry_run=True)
    assert isinstance(result, list)
    assert len(result) >= 1


def test_extract_observations_dry_run_expected_structure():
    """Each dry_run observation contains the required schema fields."""
    result = extract_observations("some text", document_id=99, dry_run=True)
    obs = result[0]

    # Required schema fields from extraction-schema.md
    assert "observation_type" in obs
    assert "verbatim_passage" in obs
    assert "page_or_section" in obs
    assert "confidence" in obs

    # Traceability fields added by extract_observations
    assert obs["document_id"] == 99
    assert obs["extraction_model"] == "dry_run"


def test_extract_observations_dry_run_no_api_key_required():
    """dry_run does not need OPENAI_API_KEY set."""
    import os

    saved = os.environ.pop("OPENAI_API_KEY", None)
    try:
        result = extract_observations("text", document_id=1, dry_run=True)
        assert isinstance(result, list)
    finally:
        if saved is not None:
            os.environ["OPENAI_API_KEY"] = saved


def test_extract_observations_raises_without_api_key():
    """extract_observations raises EnvironmentError when OPENAI_API_KEY is missing."""
    import os

    saved = os.environ.pop("OPENAI_API_KEY", None)
    try:
        with pytest.raises(EnvironmentError, match="OPENAI_API_KEY"):
            extract_observations("text", document_id=1, dry_run=False)
    finally:
        if saved is not None:
            os.environ["OPENAI_API_KEY"] = saved


# ---------------------------------------------------------------------------
# import_observations
# ---------------------------------------------------------------------------


def _valid_obs(document_id: int = 1) -> dict:
    return {
        "observation_type": "position",
        "observing_vessel_name": "USS Johnston",
        "verbatim_passage": "At 0652 we were at approximately 11-15N, 126-30E.",
        "page_or_section": "Page 3",
        "original_timestamp_text": "0652 25 OCT 1944",
        "latitude_original": "11-15N",
        "longitude_original": "126-30E",
        "confidence": 0.9,
        "document_id": document_id,
        "extraction_model": "dry_run",
    }


def test_import_observations_creates_pending_rows(db_session):
    """import_observations creates Observation rows with status='pending'."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    obs_list = [_valid_obs(doc.id)]
    ids = import_observations(obs_list, document_id=doc.id, db_session=db_session)

    assert len(ids) == 1
    row = db_session.query(Observation).filter(Observation.id == ids[0]).one()
    assert row.status == "pending"
    assert row.document_id == doc.id


def test_import_observations_all_start_pending(db_session):
    """Every created observation starts as 'pending', regardless of batch size."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    obs_list = [
        {**_valid_obs(doc.id), "observation_type": "position"},
        {**_valid_obs(doc.id), "observation_type": "speed", "verbatim_passage": "Speed 20 kts.", "page_or_section": "Page 4"},
        {**_valid_obs(doc.id), "observation_type": "course", "verbatim_passage": "Course 090.", "page_or_section": "Page 5"},
    ]
    ids = import_observations(obs_list, document_id=doc.id, db_session=db_session)

    rows = db_session.query(Observation).filter(Observation.id.in_(ids)).all()
    assert len(rows) == 3
    for row in rows:
        assert row.status == "pending"


def test_import_observations_rejects_missing_verbatim_passage(db_session):
    """import_observations raises ValueError if verbatim_passage is absent."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    bad_obs = {
        "observation_type": "speed",
        "page_or_section": "Page 2",
        # verbatim_passage intentionally omitted
    }
    with pytest.raises(ValueError, match="verbatim_passage"):
        import_observations([bad_obs], document_id=doc.id, db_session=db_session)


def test_import_observations_rejects_null_verbatim_passage(db_session):
    """import_observations also rejects observations where verbatim_passage is None."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    bad_obs = {
        "observation_type": "course",
        "verbatim_passage": None,
        "page_or_section": "Page 7",
    }
    with pytest.raises(ValueError, match="verbatim_passage"):
        import_observations([bad_obs], document_id=doc.id, db_session=db_session)


def test_import_observations_rejects_batch_on_first_failure(db_session):
    """The whole batch is rejected when any single observation fails validation."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    obs_list = [
        _valid_obs(doc.id),  # valid
        {"observation_type": "event", "page_or_section": "Page 8"},  # missing verbatim_passage
    ]
    with pytest.raises(ValueError):
        import_observations(obs_list, document_id=doc.id, db_session=db_session)

    # No rows should have been committed
    count = db_session.query(Observation).filter(Observation.document_id == doc.id).count()
    assert count == 0


def test_import_observations_records_extraction_method(db_session):
    """extraction_method and model are stored on each row."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    ids = import_observations(
        [_valid_obs(doc.id)],
        document_id=doc.id,
        db_session=db_session,
        extraction_method="ai_extraction",
        model="gpt-4o-mini",
    )

    row = db_session.query(Observation).filter(Observation.id == ids[0]).one()
    assert row.extraction_method == "ai_extraction"
    # extraction_model comes from the obs dict (set by extract_observations);
    # the model kwarg is a fallback when the dict doesn't carry it.
    assert row.extraction_model in ("dry_run", "gpt-4o-mini")


def test_import_observations_returns_ids_in_order(db_session):
    """Returned IDs are in insertion order and all exist in the database."""
    source = _make_source(db_session)
    doc = _make_document(db_session, source)

    obs_list = [
        {**_valid_obs(doc.id), "verbatim_passage": f"Passage {i}.", "page_or_section": f"Page {i}"}
        for i in range(5)
    ]
    ids = import_observations(obs_list, document_id=doc.id, db_session=db_session)

    assert len(ids) == 5
    assert ids == sorted(ids)  # IDs should be monotonically increasing
    for oid in ids:
        row = db_session.query(Observation).filter(Observation.id == oid).first()
        assert row is not None


# ---------------------------------------------------------------------------
# Storage mock (shows storage calls don't require real AWS creds in tests)
# ---------------------------------------------------------------------------


def test_document_storage_exists_uses_head_object():
    """DocumentStorage.exists calls s3.head_object (mocked — no real AWS)."""
    with patch("samar.ingestion.storage.boto3") as mock_boto3:
        mock_client = MagicMock()
        mock_boto3.client.return_value = mock_client
        mock_client.head_object.return_value = {}

        import os
        os.environ.setdefault("STORAGE_BUCKET", "test-bucket")

        storage = DocumentStorage()
        result = storage.exists("documents/1/original/test.pdf")

        assert result is True
        mock_client.head_object.assert_called_once_with(
            Bucket=storage.bucket, Key="documents/1/original/test.pdf"
        )
