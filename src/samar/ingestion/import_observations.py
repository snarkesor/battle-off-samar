"""
Import validated observation dicts into the database.

Observations created here always start with status='pending'.
They are never approved automatically — human review is required.

Usage::

    from samar.ingestion.import_observations import import_observations

    ids = import_observations(observations, document_id=42, db_session=session)
"""

from __future__ import annotations

from samar.db.models import Observation


# Fields that must be present (even if None) in every observation dict.
_REQUIRED_FIELDS = {
    "observation_type",
    "verbatim_passage",
    "page_or_section",
}


def _validate_observation(obs: dict) -> None:
    """
    Raise ValueError if the observation dict is missing a required field.

    Rules from AGENTS.md and extraction-schema.md:
    - verbatim_passage is mandatory.
    - observation_type is mandatory.
    - page_or_section is mandatory.
    """
    missing = []
    for field in _REQUIRED_FIELDS:
        if field not in obs or obs[field] is None:
            missing.append(field)
    if missing:
        raise ValueError(
            f"Observation is missing required fields: {missing}. "
            f"Every observation must include a verbatim source quotation "
            f"(verbatim_passage) and a page or section reference (page_or_section)."
        )


def import_observations(
    observations: list[dict],
    document_id: int,
    db_session,
    extraction_method: str = "ai_extraction",
    model: str | None = None,
) -> list[int]:
    """
    Validate and persist observation dicts as Observation rows.

    Parameters
    ----------
    observations:
        List of raw observation dicts, as returned by extract_observations.
    document_id:
        Database ID of the Document these observations came from.
    db_session:
        An active SQLAlchemy session.
    extraction_method:
        Recorded on each row (e.g. 'ai_extraction', 'manual', 'ocr').
    model:
        AI model name, if applicable. Stored in extraction_model.

    Returns
    -------
    list[int]
        IDs of the created Observation rows, in insertion order.

    Raises
    ------
    ValueError
        If any observation is missing verbatim_passage or another required field.
        The entire batch is rejected on the first validation failure —
        fix and retry rather than importing a partial set.
    """
    # Validate the whole batch before writing anything.
    for i, obs in enumerate(observations):
        try:
            _validate_observation(obs)
        except ValueError as exc:
            raise ValueError(f"Observation at index {i} failed validation: {exc}") from exc

    created_ids: list[int] = []

    for obs in observations:
        row = Observation(
            document_id=document_id,
            source_id=obs.get("source_id"),
            observing_vessel_id=obs.get("observing_vessel_id"),
            observed_vessel_id=obs.get("observed_vessel_id"),
            observation_type=obs.get("observation_type"),
            original_timestamp_text=obs.get("original_timestamp_text"),
            verbatim_passage=obs.get("verbatim_passage"),
            page_or_section=obs.get("page_or_section"),
            latitude_original=obs.get("latitude_original"),
            longitude_original=obs.get("longitude_original"),
            bearing_original=obs.get("bearing_original"),
            range_original=obs.get("range_original"),
            course_original=obs.get("course_original"),
            heading_original=obs.get("heading_original"),
            speed_original=obs.get("speed_original"),
            units_notes=obs.get("units_notes"),
            confidence=obs.get("confidence"),
            ambiguities=obs.get("ambiguities"),
            extraction_method=extraction_method,
            extraction_model=obs.get("extraction_model") or model,
            # AGENTS.md: AI-extracted observations start with status='pending'.
            # They are never approved without human review.
            status="pending",
        )
        db_session.add(row)
        db_session.flush()  # Assign the ID without committing the transaction.
        created_ids.append(row.id)

    return created_ids
