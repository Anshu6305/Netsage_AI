"""Human review persistence and its guard rails."""
import pytest

from app.review import store


def test_accept_edit_reject_all_persist(temp_store):
    store.record_review("C001", "Accepted", "Ana", store=temp_store)
    store.record_review("C002", "Edited", "Ana", corrected_root_cause="native VLAN mismatch",
                        correction_reason="AI matched the wrong trunk pattern",
                        store=temp_store)
    store.record_review("C003", "Rejected", "Ben",
                        correction_reason="would send the engineer to the wrong device",
                        store=temp_store)
    current = store.current_reviews(temp_store)
    assert current["C001"]["review_status"] == "Accepted"
    assert current["C002"]["review_status"] == "Edited"
    assert current["C003"]["reviewer"] == "Ben"


def test_anonymous_human_review_is_refused(temp_store):
    with pytest.raises(store.ReviewError, match="name its reviewer"):
        store.record_review("C001", "Accepted", "", store=temp_store)


def test_edit_without_a_correction_is_refused(temp_store):
    with pytest.raises(store.ReviewError, match="corrected root cause"):
        store.record_review("C001", "Edited", "Ana", correction_reason="wrong",
                            store=temp_store)


def test_rejection_without_a_reason_is_refused(temp_store):
    with pytest.raises(store.ReviewError, match="why the AI diagnosis was wrong"):
        store.record_review("C001", "Rejected", "Ana", store=temp_store)


def test_invalid_status_is_refused(temp_store):
    with pytest.raises(store.ReviewError):
        store.record_review("C001", "Maybe", "Ana", store=temp_store)


def test_history_is_append_only(temp_store):
    store.record_review("C001", "Accepted", "Ana", store=temp_store)
    store.record_review("C001", "Rejected", "Ben", correction_reason="second look: wrong",
                        store=temp_store)
    history = store.history_for("C001", temp_store)
    assert len(history) == 2, "an earlier decision must not be overwritten"
    assert store.current_reviews(temp_store)["C001"]["review_status"] == "Rejected"


def test_auto_triage_is_distinguishable_from_human_review(temp_store):
    store.record_review("C001", "Accepted", "", review_source="auto-triage",
                        store=temp_store)
    entry = store.current_reviews(temp_store)["C001"]
    assert entry["review_source"] == "auto-triage"
    assert "unconfirmed" in entry["reviewer"]
    assert store.source_counts(temp_store)["human"] == 0


def test_corrupt_line_does_not_destroy_the_audit_trail(temp_store):
    store.record_review("C001", "Accepted", "Ana", store=temp_store)
    with temp_store.open("a", encoding="utf-8") as f:
        f.write("{not json at all\n")
    store.record_review("C002", "Accepted", "Ana", store=temp_store)
    assert len(store.load_all(temp_store)) == 3
    assert store.current_reviews(temp_store)["C002"]["review_status"] == "Accepted"


def test_csv_export_round_trips(temp_store, tmp_path):
    store.record_review("C001", "Accepted", "Ana", store=temp_store)
    out = tmp_path / "review_log.csv"
    assert store.export_csv(out, temp_store) == 1
    import csv
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["case_id"] == "C001" and rows[0]["review_source"] == "human"
    assert set(store.FIELDNAMES) <= set(rows[0])
