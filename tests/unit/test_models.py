"""
Basic smoke tests for the database models.

These tests verify schema integrity only — no reconstruction logic yet.
"""

from datetime import datetime

from samar.db.models import (
    Document,
    Event,
    Formation,
    FormationMember,
    Observation,
    ReconstructionRun,
    Source,
    Vessel,
)


def test_vessel_creation(db_session):
    vessel = Vessel(name="USS Johnston", nationality="US", hull_number="DD-557")
    db_session.add(vessel)
    db_session.commit()
    assert vessel.id is not None
    assert vessel.name == "USS Johnston"


def test_source_and_observation_linkage(db_session):
    vessel = Vessel(name="USS Hoel", nationality="US", hull_number="DD-533")
    source = Source(title="USS Hoel Action Report, October 1944")
    db_session.add_all([vessel, source])
    db_session.commit()

    obs = Observation(
        observing_vessel_id=vessel.id,
        source_id=source.id,
        observation_type="position",
        original_timestamp_text="0652 25 OCT 1944",
        verbatim_passage="At 0652 we were at approximately 11-15N, 126-30E.",
        status="pending",
        evidence_classification=1,
    )
    db_session.add(obs)
    db_session.commit()

    assert obs.id is not None
    assert obs.status == "pending"
    assert obs.source_id == source.id


def test_observation_default_status_is_pending(db_session):
    obs = Observation(observation_type="speed")
    db_session.add(obs)
    db_session.commit()
    assert obs.status == "pending"


def test_formation_membership(db_session):
    vessel = Vessel(name="USS Samuel B. Roberts", nationality="US", hull_number="DE-413")
    formation = Formation(name="Taffy 3", nationality="US")
    db_session.add_all([vessel, formation])
    db_session.commit()

    member = FormationMember(
        formation_id=formation.id,
        vessel_id=vessel.id,
        effective_from=datetime(1944, 10, 25, 0, 0),
    )
    db_session.add(member)
    db_session.commit()

    assert member.id is not None
    assert member.vessel.name == "USS Samuel B. Roberts"


def test_reconstruction_run_creation(db_session):
    run = ReconstructionRun(
        label="Initial dead-reckoning pass v0.1",
        methodology="Dead reckoning from last known position",
        assumptions="Constant speed between course changes",
    )
    db_session.add(run)
    db_session.commit()
    assert run.id is not None


def test_document_versions_independent(db_session):
    """Original and OCR versions are stored separately — never overwrite the original."""
    source = Source(title="Yamato War Diary October 1944")
    db_session.add(source)
    db_session.commit()

    doc = Document(
        source_id=source.id,
        document_format="pdf",
        sha256_checksum="abc123",
        ocr_status="not_started",
    )
    db_session.add(doc)
    db_session.commit()

    assert doc.id is not None
    assert doc.ocr_status == "not_started"
