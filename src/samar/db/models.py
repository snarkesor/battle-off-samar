"""
SQLAlchemy models for the Battle off Samar reconstruction database.

Schema overview:
  vessels            — participating ships
  formations         — task groups, squadrons, divisions
  formation_members  — time-dependent vessel membership
  sources            — bibliographic source registry
  documents          — archival documents (may have multiple versions)
  document_versions  — specific stored versions of a document
  observations       — raw historical evidence (never modified after approval)
  navigational_states — derived vessel positions (versioned, never primary)
  events             — significant tactical occurrences
  event_participants — vessels involved in an event
  reconstruction_runs — versioned reconstruction outputs

IMPORTANT: observations, sources, and document rows are historical evidence.
They must never be deleted or silently overwritten. Use status fields and
superseded_by references to record corrections.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,  # retained for reference; not used as PK/FK
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

# SQLite does not auto-increment BigInteger PKs; use Integer for SQLite compat.
# PostgreSQL handles both fine. We use Integer here — BigInteger is overkill
# for a research dataset of this size in any case.
_PK = Integer

from .connection import Base


# ---------------------------------------------------------------------------
# Vessels
# ---------------------------------------------------------------------------


class Vessel(Base):
    __tablename__ = "vessels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    nationality: Mapped[str] = mapped_column(String(50), nullable=False)  # US | JP
    hull_number: Mapped[str | None] = mapped_column(String(50))
    ship_class: Mapped[str | None] = mapped_column(String(200))
    vessel_type: Mapped[str | None] = mapped_column(String(100))
    # Dimensions and performance — stored as text to preserve original units
    displacement_tons: Mapped[str | None] = mapped_column(String(100))
    length_ft: Mapped[str | None] = mapped_column(String(50))
    beam_ft: Mapped[str | None] = mapped_column(String(50))
    draft_ft: Mapped[str | None] = mapped_column(String(50))
    max_speed_kts: Mapped[str | None] = mapped_column(String(50))
    # Armament and sensors — free-text; structured detail added later
    armament_notes: Mapped[str | None] = mapped_column(Text)
    sensor_notes: Mapped[str | None] = mapped_column(Text)
    # Assignment context
    operational_assignment: Mapped[str | None] = mapped_column(String(300))
    historical_notes: Mapped[str | None] = mapped_column(Text)
    # Order-of-battle provenance: unverified | partially_verified | verified | disputed
    verification_status: Mapped[str] = mapped_column(
        String(30), default="unverified", server_default="unverified", nullable=False
    )
    source_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    formation_memberships: Mapped[list["FormationMember"]] = relationship(
        back_populates="vessel"
    )
    observations: Mapped[list["Observation"]] = relationship(
        back_populates="observing_vessel", foreign_keys="Observation.observing_vessel_id"
    )
    navigational_states: Mapped[list["NavigationalState"]] = relationship(
        back_populates="vessel"
    )


# ---------------------------------------------------------------------------
# Formations
# ---------------------------------------------------------------------------


class Formation(Base):
    __tablename__ = "formations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    nationality: Mapped[str] = mapped_column(String(50), nullable=False)
    commanding_officer: Mapped[str | None] = mapped_column(String(200))
    parent_formation_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("formations.id")
    )
    effective_from: Mapped[datetime | None] = mapped_column(DateTime)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime)
    notes: Mapped[str | None] = mapped_column(Text)
    # Order-of-battle provenance: unverified | partially_verified | verified | disputed
    verification_status: Mapped[str] = mapped_column(
        String(30), default="unverified", server_default="unverified", nullable=False
    )
    source_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    parent: Mapped["Formation | None"] = relationship(
        "Formation", remote_side="Formation.id"
    )
    members: Mapped[list["FormationMember"]] = relationship(back_populates="formation")


class FormationMember(Base):
    """Time-dependent vessel membership in a formation."""

    __tablename__ = "formation_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    formation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("formations.id"), nullable=False
    )
    vessel_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vessels.id"), nullable=False
    )
    effective_from: Mapped[datetime | None] = mapped_column(DateTime)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime)
    notes: Mapped[str | None] = mapped_column(Text)

    formation: Mapped["Formation"] = relationship(back_populates="members")
    vessel: Mapped["Vessel"] = relationship(back_populates="formation_memberships")


# ---------------------------------------------------------------------------
# Sources and Documents
# ---------------------------------------------------------------------------


class Source(Base):
    """
    Bibliographic entry — a work, not a specific stored file.
    One source may have multiple documents (e.g. different archival copies).
    """

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    originating_organization: Mapped[str | None] = mapped_column(String(300))
    author: Mapped[str | None] = mapped_column(String(300))
    date_created: Mapped[str | None] = mapped_column(String(100))  # Preserve original notation
    archival_identifier: Mapped[str | None] = mapped_column(String(300))
    source_type: Mapped[str | None] = mapped_column(
        String(100)
    )  # deck_log | action_report | war_diary | ...
    # Hierarchy tier from spec §5.2 (1 = contemporaneous primary)
    hierarchy_tier: Mapped[int | None] = mapped_column()
    notes: Mapped[str | None] = mapped_column(Text)
    zotero_key: Mapped[str | None] = mapped_column(String(100))  # Cross-reference to Zotero
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    documents: Mapped[list["Document"]] = relationship(back_populates="source")
    observations: Mapped[list["Observation"]] = relationship(back_populates="source")


class Document(Base):
    """
    A specific archival document file.
    Original files are never overwritten; OCR and annotations are separate.
    """

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sources.id"), nullable=False
    )
    title: Mapped[str | None] = mapped_column(String(500))
    original_url: Mapped[str | None] = mapped_column(Text)
    storage_path: Mapped[str | None] = mapped_column(Text)  # S3/object storage key
    document_format: Mapped[str | None] = mapped_column(String(50))  # pdf | tiff | jpg | ...
    sha256_checksum: Mapped[str | None] = mapped_column(String(64))
    acquisition_date: Mapped[datetime | None] = mapped_column(DateTime)
    ocr_status: Mapped[str] = mapped_column(
        String(50), default="not_started"
    )  # not_started | in_progress | complete | failed
    transcription_status: Mapped[str] = mapped_column(String(50), default="not_started")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    source: Mapped["Source"] = relationship(back_populates="documents")
    versions: Mapped[list["DocumentVersion"]] = relationship(back_populates="document")


class DocumentVersion(Base):
    """
    A specific stored version of a document (original, OCR output, corrected transcription).
    Original versions are immutable.
    """

    __tablename__ = "document_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("documents.id"), nullable=False
    )
    version_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # original | ocr | corrected | annotation | ai_summary
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes: Mapped[str | None] = mapped_column(Text)

    document: Mapped["Document"] = relationship(back_populates="versions")


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------


class Observation(Base):
    """
    A discrete historical assertion extracted from a source document.

    This is the central evidence table. Rows here are never modified after
    approval. Corrections create a new row with superseded_by pointing here.

    Evidence classification (from spec §2.3):
      1 = directly documented
      2 = calculated or reconstructed
      3 = analytical interpretation
      4 = speculative or cinematic assumption
    """

    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    observing_vessel_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("vessels.id")
    )
    observed_vessel_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("vessels.id")
    )
    source_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("sources.id"))
    document_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("documents.id"))

    observation_type: Mapped[str | None] = mapped_column(
        String(100)
    )  # position | course | speed | sighting | bearing | event | ...

    # Timestamps — preserve original notation alongside normalized UTC
    original_timestamp_text: Mapped[str | None] = mapped_column(String(200))
    timestamp_utc: Mapped[datetime | None] = mapped_column(DateTime)
    timestamp_notes: Mapped[str | None] = mapped_column(Text)  # Timezone assumptions etc.

    # Geographic data — preserve original alongside decimal degrees
    latitude_original: Mapped[str | None] = mapped_column(String(100))
    longitude_original: Mapped[str | None] = mapped_column(String(100))
    latitude_dd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    longitude_dd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    coordinate_notes: Mapped[str | None] = mapped_column(Text)  # Datum, conversion assumptions

    # Navigation data — preserve original units
    bearing_original: Mapped[str | None] = mapped_column(String(100))
    bearing_true: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))  # Normalized to true
    range_original: Mapped[str | None] = mapped_column(String(100))
    range_yards: Mapped[Decimal | None] = mapped_column(Numeric(10, 1))
    course_original: Mapped[str | None] = mapped_column(String(100))
    course_true: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    heading_original: Mapped[str | None] = mapped_column(String(100))
    heading_true: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    speed_original: Mapped[str | None] = mapped_column(String(100))
    speed_kts: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    units_notes: Mapped[str | None] = mapped_column(Text)

    # Source linkage
    page_or_section: Mapped[str | None] = mapped_column(String(200))
    verbatim_passage: Mapped[str | None] = mapped_column(Text)  # Required for approved obs.

    # Provenance
    extraction_method: Mapped[str | None] = mapped_column(
        String(100)
    )  # manual | ocr | ai_extraction
    extraction_model: Mapped[str | None] = mapped_column(String(100))  # Model used if AI
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))  # 0.00–1.00
    evidence_classification: Mapped[int | None] = mapped_column()  # 1–4 per spec §2.3
    ambiguities: Mapped[str | None] = mapped_column(Text)

    # Review workflow
    status: Mapped[str] = mapped_column(
        String(50), default="pending"
    )  # pending | extracted | under_review | approved | rejected | superseded
    reviewed_by: Mapped[str | None] = mapped_column(String(200))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    superseded_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("observations.id")
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    observing_vessel: Mapped["Vessel | None"] = relationship(
        back_populates="observations", foreign_keys=[observing_vessel_id]
    )
    observed_vessel: Mapped["Vessel | None"] = relationship(
        foreign_keys=[observed_vessel_id]
    )
    source: Mapped["Source | None"] = relationship(back_populates="observations")
    superseded_by: Mapped["Observation | None"] = relationship(
        "Observation", remote_side="Observation.id"
    )

    __table_args__ = (
        Index("ix_observations_vessel_time", "observing_vessel_id", "timestamp_utc"),
        Index("ix_observations_status", "status"),
        Index("ix_observations_source", "source_id"),
    )


# ---------------------------------------------------------------------------
# Navigational States (derived, versioned)
# ---------------------------------------------------------------------------


class NavigationalState(Base):
    """
    Reconstructed state of a vessel at a point in time.

    Derived from observations. Never a primary source.
    Always associated with a ReconstructionRun for version tracking.
    """

    __tablename__ = "navigational_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vessel_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vessels.id"), nullable=False
    )
    reconstruction_run_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("reconstruction_runs.id")
    )
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    latitude_dd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    longitude_dd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    # Uncertainty: radius in nautical miles (or None if not estimated)
    position_uncertainty_nm: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))

    heading_true: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    course_true: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    speed_kts: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    speed_through_water_kts: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    rate_of_turn: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))

    position_source: Mapped[str | None] = mapped_column(
        String(100)
    )  # dead_reckoning | observation | interpolation | ...
    reconstruction_method: Mapped[str | None] = mapped_column(Text)
    uncertainty_notes: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    vessel: Mapped["Vessel"] = relationship(back_populates="navigational_states")
    reconstruction_run: Mapped["ReconstructionRun | None"] = relationship(
        back_populates="navigational_states"
    )

    __table_args__ = (
        Index("ix_nav_states_vessel_time", "vessel_id", "timestamp_utc"),
        Index("ix_nav_states_run", "reconstruction_run_id"),
    )


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # contact | sighting | open_fire | torpedo_launch | ...
    start_timestamp_utc: Mapped[datetime | None] = mapped_column(DateTime)
    end_timestamp_utc: Mapped[datetime | None] = mapped_column(DateTime)
    timestamp_notes: Mapped[str | None] = mapped_column(Text)

    latitude_dd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    longitude_dd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    location_uncertainty_nm: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))
    location_notes: Mapped[str | None] = mapped_column(Text)

    description: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    participants: Mapped[list["EventParticipant"]] = relationship(
        back_populates="event"
    )


class EventParticipant(Base):
    __tablename__ = "event_participants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id"), nullable=False
    )
    vessel_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vessels.id"), nullable=False
    )
    role: Mapped[str | None] = mapped_column(String(100))  # attacker | target | observer | ...
    notes: Mapped[str | None] = mapped_column(Text)

    event: Mapped["Event"] = relationship(back_populates="participants")
    vessel: Mapped["Vessel"] = relationship()


# ---------------------------------------------------------------------------
# Reconstruction Runs
# ---------------------------------------------------------------------------


class ReconstructionRun(Base):
    """
    Versioned record of an analytical reconstruction.
    Allows comparison of successive interpretations without losing prior work.
    """

    __tablename__ = "reconstruction_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    label: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    software_version: Mapped[str | None] = mapped_column(String(100))
    observation_filter: Mapped[str | None] = mapped_column(
        Text
    )  # JSON describing which observations were used
    methodology: Mapped[str | None] = mapped_column(Text)
    assumptions: Mapped[str | None] = mapped_column(Text)
    parameters: Mapped[str | None] = mapped_column(Text)  # JSON
    known_limitations: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    navigational_states: Mapped[list["NavigationalState"]] = relationship(
        back_populates="reconstruction_run"
    )
