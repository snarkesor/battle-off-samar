"""
Load the candidate order of battle from data/seed/order_of_battle.json.

Rules:
  - Idempotent: a vessel or formation that already exists (same name and
    nationality) is skipped, never updated. Re-running cannot overwrite
    anything a researcher has edited or verified.
  - Every row loads with the verification_status given in the file
    ('unverified'). Nothing is marked verified by this loader.
  - Membership rows carry no dates. Times are not invented.
"""

import json
from pathlib import Path

from samar.db.models import Formation, FormationMember, Vessel

DEFAULT_PATH = Path(__file__).parents[3] / "data" / "seed" / "order_of_battle.json"


def load_order_of_battle(session, path: Path | str = DEFAULT_PATH) -> dict:
    """Insert missing formations, vessels and memberships. Returns counts."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    counts = {"formations": 0, "vessels": 0, "memberships": 0, "skipped": 0}

    formation_ids: dict[str, int] = {}
    for f in data["formations"]:
        existing = (
            session.query(Formation)
            .filter(Formation.name == f["name"], Formation.nationality == f["nationality"])
            .first()
        )
        if existing:
            formation_ids[f["key"]] = existing.id
            counts["skipped"] += 1
            continue
        parent_id = formation_ids.get(f["parent"]) if f.get("parent") else None
        row = Formation(
            name=f["name"],
            nationality=f["nationality"],
            commanding_officer=f.get("commanding_officer"),
            parent_formation_id=parent_id,
            verification_status=f["verification_status"],
            source_note=f.get("source_note"),
        )
        session.add(row)
        session.flush()
        formation_ids[f["key"]] = row.id
        counts["formations"] += 1

    for v in data["vessels"]:
        existing = (
            session.query(Vessel)
            .filter(Vessel.name == v["name"], Vessel.nationality == v["nationality"])
            .first()
        )
        if existing:
            counts["skipped"] += 1
            continue
        row = Vessel(
            name=v["name"],
            nationality=v["nationality"],
            hull_number=v.get("hull_number"),
            ship_class=v.get("ship_class"),
            vessel_type=v.get("vessel_type"),
            operational_assignment=v.get("operational_assignment"),
            verification_status=v["verification_status"],
            source_note=v.get("source_note"),
        )
        session.add(row)
        session.flush()
        counts["vessels"] += 1
        session.add(
            FormationMember(
                formation_id=formation_ids[v["formation"]],
                vessel_id=row.id,
                notes="Assignment at the Samar engagement per listed source. No start or end time recorded.",
            )
        )
        counts["memberships"] += 1

    session.commit()
    return counts
