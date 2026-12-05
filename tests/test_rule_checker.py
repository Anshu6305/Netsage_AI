"""The six deterministic rule families, plus the healthy control case."""
import pytest

from app.rules.checks import (ALL_CHECK_NAMES, CHECK_NAMES, MANDATORY_CHECK_NAMES,
                              check_case, run_checks, summarise)
from app.rules.parsers import parse_show_output


def _fails(findings, check=None):
    return [f for f in findings if f["status"] == "FAIL"
            and (check is None or f["check"] == check)]


# ------------------------------------------------------------- 1. dup IP
def test_duplicate_ip_detected_from_arp():
    text = ("R1# show arp\n"
            "Internet  192.168.30.1     -    00E0.F7B2.0A01    ARPA   Gi0/0.30\n"
            "PC-D> arp -a\n"
            "192.168.30.1     00-1a-2b-3c-4d-5e")
    findings = run_checks(parse_show_output(text))
    assert _fails(findings, "duplicate_ip")


def test_duplicate_ip_between_host_and_interface():
    text = ("R1# show running-config interface gi0/0.30\n"
            "interface GigabitEthernet0/0.30\n encapsulation dot1Q 30\n"
            " ip address 192.168.30.1 255.255.255.0\n"
            "SRV> show ip\n"
            "IP Address......................: 192.168.30.1\n"
            "Subnet Mask.....................: 255.255.255.0\n"
            "Default Gateway.................: 192.168.30.1")
    assert _fails(run_checks(parse_show_output(text)), "duplicate_ip")


# --------------------------------------------------------------- 2. mask
def test_wrong_mask_detected(case_index):
    _, findings = check_case(case_index["C008"])
    assert _fails(findings, "wrong_mask")


# ------------------------------------------------------------ 3. gateway
def test_gateway_mismatch_detected(case_index):
    _, findings = check_case(case_index["C005"])
    assert _fails(findings, "gateway_mismatch")


def test_gateway_off_subnet_detected():
    text = ("PC-F> show ip\n"
            "IP Address......................: 192.168.13.10\n"
            "Subnet Mask.....................: 255.255.255.0\n"
            "Default Gateway.................: 192.168.30.1")
    assert _fails(run_checks(parse_show_output(text)), "gateway_mismatch")


# ---------------------------------------------------------- 4. interface
def test_interface_down_detected_and_gateway_is_critical(case_index):
    _, findings = check_case(case_index["C006"])
    hits = _fails(findings, "interface_down")
    assert hits and hits[0]["severity"] == "CRITICAL"


# --------------------------------------------------------------- 5. VLAN
def test_missing_vlan_detected(case_index):
    _, findings = check_case(case_index["C001"])
    assert _fails(findings, "missing_vlan")


def test_trunk_missing_allowed_vlan_detected(case_index):
    _, findings = check_case(case_index["C002"])
    assert _fails(findings, "missing_vlan")


def test_native_vlan_mismatch_detected_as_a_trunk_fault(case_index):
    """A native-VLAN disagreement is reported as trunk_mismatch, not as a
    missing VLAN - it was moved out of missing_vlan so the finding names the
    actual fault."""
    _, findings = check_case(case_index["C004"])
    assert _fails(findings, "trunk_mismatch")
    assert not _fails(findings, "missing_vlan")


# -------------------------------------------------------------- 6. route
def test_missing_route_detected(case_index):
    case = case_index["C017"]
    _, findings = check_case(case, expected_routes=case.get("expected_routes"))
    assert _fails(findings, "missing_route")


# ------------------------------------------------------------ behaviours
def test_clean_control_case_produces_zero_findings(control_case):
    _, findings = check_case(control_case,
                             expected_routes=control_case["expected_routes"])
    assert not _fails(findings), \
        f"false positives on the healthy control: {[f['check'] for f in _fails(findings)]}"
    passed = {f["check"] for f in findings if f["status"] == "PASS"}
    assert set(MANDATORY_CHECK_NAMES) <= passed, \
        ("every mandatory check should positively PASS on the control case, not merely "
         f"skip; missing: {sorted(set(MANDATORY_CHECK_NAMES) - passed)}")


def test_missing_evidence_is_skipped_not_passed():
    """A check with nothing to evaluate must report SKIPPED, never PASS -
    otherwise an absent `show` command looks like a healthy network."""
    _, findings = check_case({"case_id": "EMPTY", "show_output": ""})
    assert all(f["status"] == "SKIPPED" for f in findings)


def test_the_mandatory_six_are_never_removed():
    """The Cisco brief requires these six. The extension set may grow; this
    list may not shrink."""
    assert MANDATORY_CHECK_NAMES == [
        "duplicate_ip", "wrong_mask", "gateway_mismatch",
        "interface_down", "missing_vlan", "missing_route",
    ]
    assert set(MANDATORY_CHECK_NAMES) <= set(ALL_CHECK_NAMES)


@pytest.mark.parametrize("check", ALL_CHECK_NAMES)
def test_every_check_reports_on_every_case(check, cases):
    """No check may silently vanish from a case's report."""
    for case in cases[:5]:
        _, findings = check_case(case)
        assert any(f["check"] == check for f in findings), \
            f"{check} produced no verdict for {case['case_id']}"


def test_finding_shape_matches_the_documented_schema(case_index):
    _, findings = check_case(case_index["C001"])
    for f in findings:
        assert set(f) >= {"check", "status", "severity", "evidence", "message"}
        assert f["status"] in ("PASS", "FAIL", "SKIPPED")
        assert f["severity"] in ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL")


def test_checker_survives_malformed_input():
    findings = run_checks(parse_show_output("\x00garbage\nnot a show command"))
    assert findings and all(f["status"] in ("PASS", "FAIL", "SKIPPED") for f in findings)
