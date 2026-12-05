"""Grader and evaluation metrics."""
from app.evaluation.evaluate import evaluate, to_markdown
from app.evaluation.grader import grade, is_abstention


def test_exact_concept_match_is_correct():
    g = grade("VLAN 20 does not exist in the switch's VLAN database.",
              "VLAN 20 is not present in the VLAN database, so the port is inactive.")
    assert g["verdict"] == "CORRECT" and g["proposed_status"] == "Accepted"


def test_different_fault_is_incorrect():
    g = grade("VLAN 30 is missing from the trunk's allowed-VLAN list.",
              "Native VLAN mismatch between the two trunk endpoints.")
    assert g["verdict"] == "INCORRECT" and g["proposed_status"] == "Rejected"


def test_extra_assertion_is_partial():
    g = grade("Different OSPF areas, and there is also no route to the remote network.",
              "R1 and R2 advertise the link in different OSPF areas (area 0 vs area 1).")
    assert g["verdict"] == "PARTIAL" and g["proposed_status"] == "Edited"


def test_abstention_is_tracked_separately():
    assert is_abstention("Insufficient evidence to determine a root cause.")
    g = grade("Insufficient evidence to identify a specific root cause.", "anything")
    assert g["verdict"] == "ABSTAINED"


def test_evaluation_metrics_are_internally_consistent(run_record):
    ev = evaluate(run_record)
    t = ev["totals"]
    assert t["total_cases"] == len(run_record["results"])
    assert (t["correct_first_pass"] + t["partially_correct"] + t["incorrect"]
            + t["abstained_insufficient_evidence"] + t["ungradeable"]
            + t["pipeline_errors"]) == t["total_cases"]
    assert len(ev["per_case"]) == t["total_cases"]


def test_mock_runs_are_labelled_as_mock(run_record):
    ev = evaluate(run_record)
    if run_record.get("is_mock"):
        assert "MOCK" in ev["provenance"]["label"]
        assert "MOCK / TEST EVALUATION" in to_markdown(ev)


def test_auto_triage_never_counts_as_human_review(run_record):
    ev = evaluate(run_record, reviews={
        "C001": {"review_status": "Accepted", "review_source": "auto-triage"},
        "C002": {"review_status": "Rejected", "review_source": "auto-triage"},
    })
    assert ev["human_review"]["reviewed_by_human"] == 0
    assert ev["human_review"]["human_correction_rate"] is None
    assert ev["human_review"]["auto_triage_only"]["count"] == 2


def test_human_correction_rate_uses_human_entries_only(run_record):
    ev = evaluate(run_record, reviews={
        "C001": {"review_status": "Accepted", "review_source": "human"},
        "C002": {"review_status": "Rejected", "review_source": "human"},
        "C003": {"review_status": "Rejected", "review_source": "auto-triage"},
    })
    assert ev["human_review"]["reviewed_by_human"] == 2
    assert ev["human_review"]["human_correction_rate"] == 0.5
