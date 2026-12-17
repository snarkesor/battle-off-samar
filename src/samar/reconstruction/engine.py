"""
Navigational reconstruction engine — skeleton.

This module will convert approved historical observations into probable
geographic positions and vessel movement tracks.

Current state: data structures and stubs only.
Milestone 4 will implement the full engine.

Key principle: positions produced here are DERIVED data.
They must never be confused with or written back into observations.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass
class PositionEstimate:
    """
    A reconstructed geographic position for one vessel at one time.

    uncertainty_nm: 1-sigma radius in nautical miles, or None if not estimated.
    source: how this position was derived.
    """

    vessel_id: int
    timestamp_utc: datetime
    latitude_dd: Decimal
    longitude_dd: Decimal
    uncertainty_nm: Decimal | None = None
    heading_true: Decimal | None = None
    course_true: Decimal | None = None
    speed_kts: Decimal | None = None
    source: str = "unknown"  # dead_reckoning | observation | interpolation | ...
    notes: str = ""


@dataclass
class VesselTrack:
    """An ordered sequence of position estimates for one vessel."""

    vessel_id: int
    reconstruction_run_id: int | None
    positions: list[PositionEstimate] = field(default_factory=list)

    def at_time(self, t: datetime) -> PositionEstimate | None:
        """Return the nearest position estimate at or before time t."""
        candidates = [p for p in self.positions if p.timestamp_utc <= t]
        if not candidates:
            return None
        return max(candidates, key=lambda p: p.timestamp_utc)


class ReconstructionEngine:
    """
    Converts approved observations into vessel tracks.

    Milestone 4 will implement:
      - dead reckoning
      - course-and-speed integration
      - bearing and range constraints
      - relative positioning
      - formation constraints
      - turning models
      - interpolation
      - uncertainty propagation
      - multiple competing reconstructions
    """

    def __init__(self, db_session, reconstruction_run_id: int | None = None):
        self.session = db_session
        self.run_id = reconstruction_run_id

    def reconstruct(self, vessel_ids: list[int] | None = None) -> list[VesselTrack]:
        """
        Run the reconstruction for the specified vessels (or all if None).

        Returns a list of VesselTrack objects.
        Does not persist results — call save_tracks() separately.
        """
        raise NotImplementedError("Reconstruction engine not yet implemented (Milestone 4)")

    def save_tracks(self, tracks: list[VesselTrack]) -> None:
        """Persist reconstructed tracks to navigational_states table."""
        raise NotImplementedError("Reconstruction engine not yet implemented (Milestone 4)")
