"""Tests for the order-of-battle seed loader."""

from samar.db.models import Formation, FormationMember, Vessel
from samar.db.seed import load_order_of_battle


def test_seed_loads_expected_counts(db_session):
    counts = load_order_of_battle(db_session)
    assert counts["vessels"] == 36
    assert counts["formations"] == 7
    assert db_session.query(Vessel).filter(Vessel.nationality == "US").count() == 13
    assert db_session.query(Vessel).filter(Vessel.nationality == "JP").count() == 23


def test_seed_marks_everything_unverified(db_session):
    load_order_of_battle(db_session)
    statuses = {v.verification_status for v in db_session.query(Vessel).all()}
    statuses |= {f.verification_status for f in db_session.query(Formation).all()}
    assert statuses == {"unverified"}


def test_seed_is_idempotent(db_session):
    load_order_of_battle(db_session)
    second = load_order_of_battle(db_session)
    assert second["vessels"] == 0
    assert second["formations"] == 0
    assert db_session.query(Vessel).count() == 36


def test_seed_never_overwrites_edited_rows(db_session):
    load_order_of_battle(db_session)
    johnston = db_session.query(Vessel).filter(Vessel.name == "USS Johnston").one()
    johnston.verification_status = "verified"
    db_session.commit()
    load_order_of_battle(db_session)
    johnston = db_session.query(Vessel).filter(Vessel.name == "USS Johnston").one()
    assert johnston.verification_status == "verified"


def test_every_vessel_has_one_membership_without_dates(db_session):
    load_order_of_battle(db_session)
    members = db_session.query(FormationMember).all()
    assert len(members) == 36
    assert all(m.effective_from is None and m.effective_to is None for m in members)


def test_destroyer_groups_carry_source_conflict_note(db_session):
    load_order_of_battle(db_session)
    groups = db_session.query(Formation).filter(Formation.name.like("Destroyer group%")).all()
    assert len(groups) == 2
    assert all("SOURCE CONFLICT" in g.source_note for g in groups)
