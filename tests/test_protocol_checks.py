"""The protocol extension checks, alongside the mandatory six."""
import pytest

from app.rules.checks import ALL_CHECK_NAMES, MANDATORY_CHECK_NAMES, check_case, run_checks
from app.rules.parsers import parse_show_output
from app.rules.protocol_checks import EXTENDED_CHECK_NAMES


def _run(text, expected_routes=None):
    return run_checks(parse_show_output(text))


def _status(findings, check):
    hits = [f for f in findings if f["check"] == check]
    assert hits, f"{check} produced no verdict"
    return hits[0]["status"]


def _fails(findings, check=None):
    return [f for f in findings if f["status"] == "FAIL"
            and (check is None or f["check"] == check)]


def test_extension_set_does_not_overlap_the_mandatory_six():
    assert not set(EXTENDED_CHECK_NAMES) & set(MANDATORY_CHECK_NAMES)
    assert ALL_CHECK_NAMES == MANDATORY_CHECK_NAMES + EXTENDED_CHECK_NAMES


# ------------------------------------------------------ dhcp_service_disabled
def test_dhcp_service_disabled_detected():
    findings = _run("Router#show running-config | include dhcp\n"
                    "no service dhcp\nip dhcp pool TESTPOOL")
    hits = _fails(findings, "dhcp_service_disabled")
    assert hits and hits[0]["severity"] == "CRITICAL"
    assert "no service dhcp" in hits[0]["evidence"]


def test_dhcp_service_enabled_passes():
    findings = _run("Router#show running-config | include dhcp\n"
                    "ip dhcp pool TESTPOOL\nservice dhcp")
    assert _status(findings, "dhcp_service_disabled") == "PASS"


def test_dhcp_service_check_skips_when_there_is_no_dhcp_config():
    findings = _run("SW1#show vlan brief\n1    default    active    Fa0/1")
    assert _status(findings, "dhcp_service_disabled") == "SKIPPED"


# ---------------------------------------------------------- dhcp_pool_mismatch
def test_dhcp_pool_default_router_off_subnet_detected():
    findings = _run("R1#show ip dhcp pool\n"
                    " Network            : 192.168.13.0     mask 255.255.255.0\n"
                    " Default router     : 192.168.30.1")
    assert _fails(findings, "dhcp_pool_mismatch")


def test_dhcp_pool_exhaustion_detected():
    findings = _run("R1#show ip dhcp pool\n"
                    " Total addresses                : 30\n"
                    " Leased addresses               : 30")
    hits = _fails(findings, "dhcp_pool_mismatch")
    assert hits and "fully leased" in hits[0]["message"]


def test_healthy_pool_passes():
    findings = _run("R1#show ip dhcp pool\n"
                    " Network            : 192.168.10.0     mask 255.255.255.0\n"
                    " Default router     : 192.168.10.1\n"
                    " Total addresses                : 254\n"
                    " Leased addresses               : 1")
    assert _status(findings, "dhcp_pool_mismatch") == "PASS"


# --------------------------------------------------------------- trunk_mismatch
def test_native_vlan_mismatch_detected(case_index):
    _, findings = check_case(case_index["C004"])
    hits = _fails(findings, "trunk_mismatch")
    assert hits
    assert "native" in hits[0]["message"].lower()


def test_matching_native_vlans_pass(control_case):
    _, findings = check_case(control_case)
    assert _status(findings, "trunk_mismatch") == "PASS"


# -------------------------------------------------------------- acl_not_applied
def test_acl_defined_but_not_bound_detected(case_index):
    _, findings = check_case(case_index["C032"])
    assert _fails(findings, "acl_not_applied")


def test_acl_bound_passes():
    findings = _run("R1#show ip interface gi0/0.30\n"
                    "  Inbound  access list is 102\n"
                    "R1#show access-lists 102\n"
                    "Extended IP access list 102\n    10 permit ip any any")
    assert _status(findings, "acl_not_applied") == "PASS"


# ------------------------------------------------------------- nat_designation
def test_missing_nat_designation_detected(case_index):
    _, findings = check_case(case_index["C025"])
    assert _fails(findings, "nat_designation")


def test_narrowly_filtered_capture_is_inconclusive_not_a_failure(case_index):
    """`show running-config | include ip nat inside source static` cannot show
    the `ip nat inside` interface lines, so their absence proves nothing.
    Reporting FAIL there would be a guess."""
    _, findings = check_case(case_index["C027"])
    assert _status(findings, "nat_designation") == "SKIPPED"
    assert not _fails(findings, "nat_designation")


def test_both_designations_present_passes():
    findings = _run("R1#show running-config\n"
                    "ip nat inside source list 1 interface Serial0/1/0 overload\n"
                    "interface GigabitEthernet0/0\n ip nat inside\n"
                    "interface Serial0/1/0\n ip nat outside")
    assert _status(findings, "nat_designation") == "PASS"


# ---------------------------------------------------- nat_interface_reference
def test_nat_rule_pointing_at_a_dead_interface_detected(case_index):
    _, findings = check_case(case_index["C028"])
    hits = _fails(findings, "nat_interface_reference")
    assert hits and "Serial0/2/0" in hits[0]["evidence"]


def test_nat_rule_pointing_at_a_live_interface_passes(case_index):
    _, findings = check_case(case_index["C025"])
    assert _status(findings, "nat_interface_reference") == "PASS"


# ------------------------------------------------------------------ dns_config
def test_public_resolver_pushed_by_dhcp_detected(case_index):
    _, findings = check_case(case_index["C013"])
    hits = _fails(findings, "dns_config")
    assert hits and "8.8.8.8" in hits[0]["evidence"]


def test_dead_static_resolver_detected(case_index):
    _, findings = check_case(case_index["C016"])
    assert _fails(findings, "dns_config")


def test_private_resolver_passes():
    findings = _run("R1#show ip dhcp pool VLAN10-POOL\n dns-server         : 192.168.99.10")
    assert _status(findings, "dns_config") == "PASS"


# ------------------------------------------------------------------ behaviour
@pytest.mark.parametrize("check", EXTENDED_CHECK_NAMES)
def test_extension_checks_report_skipped_on_empty_evidence(check):
    _, findings = check_case({"case_id": "EMPTY", "show_output": ""})
    assert _status(findings, check) == "SKIPPED"


def test_extension_checks_never_fire_on_the_control_case(control_case):
    _, findings = check_case(control_case,
                             expected_routes=control_case["expected_routes"])
    for check in EXTENDED_CHECK_NAMES:
        assert not _fails(findings, check), f"{check} false-positived on the control case"


def test_extension_checks_survive_garbage():
    findings = _run("\x00\x01 not cisco output at all ???")
    for check in EXTENDED_CHECK_NAMES:
        assert _status(findings, check) in ("PASS", "FAIL", "SKIPPED")
