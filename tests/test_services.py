"""
The service layer — the whole application without a browser.

Because the Streamlit pages hold no business logic, everything the UI can do
is reachable from here. These tests are the reason the app can be trusted
without clicking through it.
"""
import pytest

from app import config
from app.review import store
from app.services import (analytics_service, case_service, diagnosis_service,
                          evidence_service, review_service)


# ------------------------------------------------------------ case_service
def test_loads_the_whole_dataset(cases):
    assert len(case_service.all_cases()) == len(cases)
    assert case_service.dataset_summary()["categories_covered"] == 8


def test_get_case_and_missing_case():
    assert case_service.get_case("C001")["case_id"] == "C001"
    with pytest.raises(case_service.CaseNotFound):
        case_service.get_case("NOPE-999")


def test_search_and_filter():
    assert any(c["case_id"] == "PT-DHCP-001" for c in case_service.search("dhcp"))
    vlan = case_service.filter_cases(category="VLAN")
    assert vlan and all(c["category"] == "VLAN" for c in vlan)
    real = case_service.filter_cases(provenance="verified_packet_tracer")
    assert [c["case_id"] for c in real] == ["PT-DHCP-001"]


def test_provenance_helpers():
    real = case_service.get_case("PT-DHCP-001")
    assert case_service.is_real(real)
    assert "Verified" in case_service.provenance_label(real)
    assert case_service.provenance_blurb(real)
    assert not case_service.is_real(case_service.get_case("C001"))


def test_lab_spec_exists_for_every_case(cases):
    missing = [c["case_id"] for c in cases if case_service.lab_spec_path(c) is None]
    assert not missing, f"no lab specification generated for: {missing}"


# -------------------------------------------------------- evidence_service
def test_normalise_cleans_without_altering_content():
    raw = "﻿Router#show ip route\r\n  192.168.10.0/24 is directly connected   \r\n"
    out = evidence_service.normalise(raw)
    assert out.startswith("Router#")
    assert "\r" not in out and "﻿" not in out
    assert "192.168.10.0/24" in out


def test_smart_quotes_are_converted():
    assert evidence_service.normalise("ip address ‘10.0.0.1’") == \
        "ip address '10.0.0.1'"


def test_looks_like_cisco_output():
    assert evidence_service.looks_like_cisco_output(
        "Router#show ip interface brief\nFastEthernet0/0  192.168.10.1  YES manual up up")
    assert not evidence_service.looks_like_cisco_output("hello there")
    assert not evidence_service.looks_like_cisco_output("")


def test_describe_reports_structure():
    info = evidence_service.describe(
        "Router#show ip interface brief\n"
        "FastEthernet0/0        192.168.10.1    YES manual up                    up")
    assert info["command_count"] == 1
    assert info["interfaces"] == 1
    assert info["looks_like_cisco"] is True


# ------------------------------------------------------- diagnosis_service
def test_rule_checks_run_without_a_provider():
    """The deterministic stage must work with no API key, no network, no model."""
    case = case_service.get_case("PT-DHCP-001")
    result = diagnosis_service.run_rule_checks(case)
    assert result["summary"]["FAIL"] == 1
    assert result["failures"][0]["check"] == "dhcp_service_disabled"


def test_headline_formats_the_top_finding():
    case = case_service.get_case("PT-DHCP-001")
    result = diagnosis_service.run_rule_checks(case)
    assert diagnosis_service.headline(result["findings"]).startswith("[critical]")


def test_headline_when_nothing_fires(control_case):
    result = diagnosis_service.run_rule_checks(control_case)
    assert "No deterministic rule violation" in diagnosis_service.headline(
        result["findings"])


def test_provider_status_reports_missing_keys(monkeypatch):
    monkeypatch.setattr(config, "env", lambda name, default="": "")
    assert diagnosis_service.provider_status("mock")["ready"] is True
    status = diagnosis_service.provider_status("anthropic")
    assert status["ready"] is False and "ANTHROPIC_API_KEY" in status["message"]


def test_unavailable_provider_raises_a_clear_error(monkeypatch):
    monkeypatch.setattr(config, "env", lambda name, default="": "")
    with pytest.raises(diagnosis_service.DiagnosisUnavailable):
        diagnosis_service.resolve_provider("openai")


def test_full_diagnosis_runs_on_mock():
    case = case_service.get_case("C001")
    result = diagnosis_service.run_full_diagnosis(case, "mock")
    assert result.ok and result.diagnosis.is_mock


# ---------------------------------------------------------- review_service
@pytest.fixture
def store_path(tmp_path, monkeypatch):
    path = tmp_path / "review_store.jsonl"
    monkeypatch.setattr(config, "REVIEW_STORE_JSONL", path)
    monkeypatch.setattr(config, "REVIEW_LOG_CSV", tmp_path / "review_log.csv")
    return path


class _Diag:
    root_cause = "VLAN 20 is missing from the switch database"
    osi_layer = "Layer 2"
    confidence = "high"
    provider = "mock"
    model = "netsage-mock-heuristic-v1"
    is_mock = True
    evidence_grounded = True


def test_record_accept_edit_reject(store_path):
    case = case_service.get_case("C001")
    review_service.record(case, _Diag(), "Accepted", "Ana")
    assert store.current_reviews(store_path)["C001"]["review_status"] == "Accepted"

    review_service.record(case, _Diag(), "Edited", "Ana",
                          corrected_root_cause="native VLAN mismatch",
                          correction_reason="matched the wrong trunk pattern")
    entry = store.current_reviews(store_path)["C001"]
    assert entry["review_status"] == "Edited"
    assert entry["final_diagnosis"] == "native VLAN mismatch"
    # the AI's original is preserved alongside the correction
    assert entry["ai_root_cause"] == _Diag.root_cause


def test_accept_keeps_the_ai_diagnosis_as_final(store_path):
    review_service.record(case_service.get_case("C001"), _Diag(), "Accepted", "Ana")
    assert store.current_reviews(store_path)["C001"]["final_diagnosis"] == _Diag.root_cause


def test_verification_requires_an_existing_review(store_path):
    with pytest.raises(review_service.ReviewError, match="no review decision yet"):
        review_service.record_verification("C001", "VERIFIED", "worked", "Ana")


def test_verification_lifecycle(store_path):
    case = case_service.get_case("PT-DHCP-001")
    review_service.record(case, _Diag(), "Accepted", "Ana")
    assert store.current_reviews(store_path)["PT-DHCP-001"]["fix_state"] == "RECOMMENDED"

    review_service.record_verification("PT-DHCP-001", "EXECUTED",
                                       "Ran `service dhcp` on Router0.", "Ana")
    assert store.current_reviews(store_path)["PT-DHCP-001"]["fix_state"] == "EXECUTED"

    review_service.record_verification(
        "PT-DHCP-001", "VERIFIED",
        "PC0 leased 192.168.10.2 and reports DHCP request successful.", "Ana")
    entry = store.current_reviews(store_path)["PT-DHCP-001"]
    assert entry["fix_state"] == "VERIFIED"
    assert "verified working" in entry["verification_status"]


def test_verification_requires_a_note_and_a_name(store_path):
    review_service.record(case_service.get_case("C001"), _Diag(), "Accepted", "Ana")
    with pytest.raises(review_service.ReviewError, match="requires a note"):
        review_service.record_verification("C001", "VERIFIED", "", "Ana")
    with pytest.raises(review_service.ReviewError, match="named person"):
        review_service.record_verification("C001", "EXECUTED", "did the thing", "")


def test_failed_verification_is_recordable(store_path):
    review_service.record(case_service.get_case("C001"), _Diag(), "Accepted", "Ana")
    review_service.record_verification("C001", "FAILED",
                                       "Applied the fix; symptom persists.", "Ana")
    entry = store.current_reviews(store_path)["C001"]
    assert entry["fix_state"] == "FAILED"
    assert "did not resolve" in entry["verification_status"]


def test_confirm_as_human_promotes_a_staged_entry(store_path):
    store.record_review("C001", "Rejected", "", review_source="assistant-review",
                        correction_reason="the AI read the line backwards",
                        corrected_root_cause="ACL applied in the wrong direction",
                        store=store_path)
    assert store.human_reviews(store_path) == {}

    review_service.confirm_as_human("C001", "Ana", "Agreed.")
    entry = store.current_reviews(store_path)["C001"]
    assert entry["review_source"] == "human"
    assert entry["reviewer"] == "Ana"
    assert entry["review_status"] == "Rejected"
    assert "the AI read the line backwards" in entry["correction_reason"]
    # the staged entry survives in the audit trail
    assert len(store.history_for("C001", store_path)) == 2


def test_confirm_requires_a_name(store_path):
    store.record_review("C001", "Accepted", "", review_source="auto-triage",
                        store=store_path)
    with pytest.raises(review_service.ReviewError, match="requires your name"):
        review_service.confirm_as_human("C001", "")


def test_queue_holds_everything_without_a_human_decision(store_path):
    """A case with no review at all is awaiting a human just as much as one
    carrying a staged proposal."""
    cases = case_service.all_cases()
    assert len(review_service.queue(cases)) == len(cases)

    store.record_review("C001", "Accepted", "", review_source="auto-triage",
                        store=store_path)
    assert len(review_service.queue(cases)) == len(cases)  # staged is still pending

    review_service.confirm_as_human("C001", "Ana")
    remaining = review_service.queue(cases)
    assert len(remaining) == len(cases) - 1
    assert "C001" not in {r["case_id"] for r in remaining}


def test_queue_lists_the_ai_failures_first(store_path):
    cases = case_service.all_cases()
    store.record_review("C001", "Accepted", "", review_source="auto-triage",
                        store=store_path)
    store.record_review("C002", "Rejected", "", review_source="assistant-review",
                        correction_reason="wrong device", corrected_root_cause="x",
                        store=store_path)
    ids = [r["case_id"] for r in review_service.queue(cases)]
    assert ids.index("C002") < ids.index("C001")


# ------------------------------------------------------- analytics_service
def test_overview_returns_every_section():
    data = analytics_service.overview()
    for key in ("dataset", "provenance", "review", "rules", "evaluation", "confidence"):
        assert key in data


def test_per_case_table_covers_every_case(cases):
    rows = analytics_service.per_case_table()
    assert len(rows) == len(cases)
    assert {r["case_id"] for r in rows} == {c["case_id"] for c in cases}


def test_provenance_metrics_match_the_dataset(cases):
    metrics = analytics_service.provenance_metrics()
    assert metrics["total"] == len(cases)
    assert metrics["counts"]["verified_packet_tracer"] == 1


def test_analytics_never_counts_staged_entries_as_human(store_path):
    store.record_review("C001", "Rejected", "", review_source="assistant-review",
                        correction_reason="x", corrected_root_cause="y", store=store_path)
    store.record_review("C002", "Accepted", "", review_source="auto-triage",
                        store=store_path)
    metrics = analytics_service.review_metrics()
    assert metrics["reviewed_by_human"] == 0
    assert metrics["human"]["correction_rate"] is None
    assert metrics["awaiting_human"] == 2
