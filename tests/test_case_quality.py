"""
Technical quality of the case dataset.

These encode the checks from the final audit, which found four cases whose
evidence, symptom, stated fault and fix did not all agree (C014, C022, C023,
C026). Each was corrected; these tests stop that class of error returning.

A case is only useful if a networking engineer reading it agrees the evidence
supports the fault, and following the fix would actually resolve it.
"""
import ipaddress
import re

import pytest

VALID_LAYERS = {"Layer 1", "Layer 1/2", "Layer 2", "Layer 3", "Layer 3/4",
                "Layer 4", "Layer 7", "n/a"}
VALID_SEVERITY = {"Critical", "High", "Medium", "Low", "Info"}
VALID_DIFFICULTY = {"easy", "moderate", "hard"}

# The OSI layers each fault family can plausibly sit at.
PLAUSIBLE_LAYERS = {
    "VLAN": {"Layer 2"},
    "Gateway": {"Layer 3"},
    "DHCP": {"Layer 3", "Layer 7"},
    "DNS": {"Layer 7", "Layer 3/4"},
    "Routing": {"Layer 3"},
    "ACL": {"Layer 3", "Layer 3/4", "Layer 4"},
    "NAT": {"Layer 3", "Layer 3/4"},
    "Wireless": {"Layer 1", "Layer 1/2", "Layer 2", "Layer 3/4"},
}

IPV4 = r"\b(?:\d{1,3}\.){3}\d{1,3}\b"


def test_osi_layers_are_from_the_documented_vocabulary(cases):
    bad = [(c["case_id"], c["osi_layer"]) for c in cases
           if c["osi_layer"] not in VALID_LAYERS]
    assert not bad, f"unknown OSI layers: {bad}"


def test_osi_layer_is_plausible_for_the_fault_family(cases):
    bad = []
    for c in cases:
        allowed = PLAUSIBLE_LAYERS.get(c["category"])
        if allowed and c["osi_layer"] not in allowed:
            bad.append((c["case_id"], c["category"], c["osi_layer"]))
    assert not bad, f"implausible category/layer pairings: {bad}"


def test_severity_and_difficulty_vocabularies(cases):
    assert not [c["case_id"] for c in cases if c["severity"] not in VALID_SEVERITY]
    assert not [c["case_id"] for c in cases
                if c.get("difficulty") not in VALID_DIFFICULTY]


def test_every_ipv4_literal_is_valid(cases):
    """A typo in an address makes a case unreproducible and the evidence wrong."""
    bad = []
    for c in cases:
        blob = " ".join(str(c.get(f, "")) for f in
                        ("show_output", "topology_note", "expected_fault",
                         "expected_fix", "baseline_output", "supporting_output"))
        for ip in set(re.findall(IPV4, blob)):
            try:
                ipaddress.ip_address(ip)
            except ValueError:
                bad.append((c["case_id"], ip))
    assert not bad, f"invalid IPv4 literals: {bad}"


def test_every_subnet_mask_is_a_valid_contiguous_netmask(cases):
    bad = []
    for c in cases:
        for m in set(re.findall(r"\b255\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
                                c["show_output"] + c["expected_fix"])):
            try:
                ipaddress.IPv4Network(f"0.0.0.0/{m}")
            except ValueError:
                bad.append((c["case_id"], m))
    assert not bad, f"invalid netmasks: {bad}"


def test_verification_command_is_a_verification_action(cases):
    verbs = ("show", "ping", "nslookup", "ipconfig", "release", "renew", "n/a", "test")
    bad = [(c["case_id"], c["verification_command"]) for c in cases
           if not any(v in c["verification_command"].lower() for v in verbs)]
    assert not bad, f"verification_command is not a verification action: {bad}"


def test_fix_and_verification_are_substantive(cases):
    thin = [c["case_id"] for c in cases
            if len(c["expected_fix"]) < 25 or len(c["expected_verification"]) < 20]
    assert not thin, f"fix or verification text is too thin to act on: {thin}"


def test_acl_direction_is_coherent_with_the_evidence(cases):
    """An ACL whose entries filter DESTINATION ports controls client requests,
    which enter a VLAN subinterface inbound. A topology note claiming the
    opposite contradicts its own evidence - this was the fault in C014."""
    bad = []
    for c in cases:
        if "acl" not in (c["category"] + c["concept_tag"]).lower():
            continue
        if "wrong direction" in c["concept_tag"].lower():
            continue  # the direction is the fault in that case, by design
        has_dest_ports = bool(re.search(r"permit \w+ any any eq \d+", c["show_output"], re.I))
        says_outbound = "outbound" in c["topology_note"].lower()
        if has_dest_ports and says_outbound:
            bad.append(c["case_id"])
    assert not bad, (f"destination-port permits imply an inbound ACL, but the topology "
                     f"note says outbound: {bad}")


def test_acl_intent_and_entries_agree(cases):
    """If a case says an ACL should deny a protocol, the ACL must not permit it.
    This was the fault in C023, where the list permitted the very thing the
    stated intent was to block."""
    bad = []
    for c in cases:
        topo = c["topology_note"].lower()
        m = re.search(r"should deny (\w+)", topo)
        if not m:
            continue
        target = m.group(1)
        port = {"telnet": "23", "ssh": "22", "http": "80", "https": "443"}.get(target)
        if not port:
            continue
        if re.search(rf"permit tcp any any eq {port}\b", c["show_output"], re.I):
            bad.append((c["case_id"], target))
    assert not bad, f"ACL permits the protocol the case says it should deny: {bad}"


def test_wildcard_masks_in_evidence_are_plausible(cases):
    """A wildcard of 0.0.0.0 is an exact-host match. That is legitimate only
    where the case is explicitly about a wildcard error."""
    for c in cases:
        for m in re.finditer(r"permit (" + IPV4 + r") 0\.0\.0\.0\b", c["show_output"]):
            about_wildcard = "wildcard" in (c["concept_tag"] + c["expected_fault"]).lower()
            assert about_wildcard, (
                f"{c['case_id']}: evidence contains an exact-host wildcard "
                f"({m.group(1)} 0.0.0.0) but the case is not about a wildcard error")


def test_match_counters_support_the_stated_fault(cases):
    """Where a case's evidence shows ACL match counters, a rule the fault says
    is never reached must show zero matches - otherwise the evidence
    contradicts the diagnosis."""
    for c in cases:
        if "never reached" not in c["expected_fault"].lower() \
                and "never evaluated" not in c["expected_fault"].lower():
            continue
        counters = re.findall(r"\((\d+) matches\)", c["show_output"])
        assert counters, (f"{c['case_id']}: the fault claims rules are never reached but "
                          f"the evidence shows no match counters to prove it")
        assert "0" in counters, (
            f"{c['case_id']}: the fault claims rules are never reached, but no rule shows "
            f"zero matches")


def test_symptom_and_fault_do_not_contradict_on_scope(cases):
    """If the symptom says one group is unaffected, the fault must not be
    described as affecting everything."""
    bad = []
    for c in cases:
        sym = c["symptom"].lower()
        fault = c["expected_fault"].lower()
        partial = any(p in sym for p in ("unaffected", "fine", "works normally",
                                         "can reach each other", "are unaffected"))
        total = any(t in fault for t in ("every client on the segment",
                                         "all traffic on every interface"))
        if partial and total:
            bad.append(c["case_id"])
    assert not bad, f"symptom says partial impact but the fault says total: {bad}"


def test_next_command_relates_to_the_fault_family(cases):
    """The recommended next command should be a diagnostic action, not prose."""
    bad = [(c["case_id"], c["next_command"]) for c in cases
           if not re.match(r"^\s*(show|ping|nslookup|ipconfig|n/a|traceroute|debug)",
                           c["next_command"], re.I)]
    assert not bad, f"next_command does not begin with a diagnostic command: {bad}"


@pytest.mark.parametrize("field", ["symptom", "topology_note", "expected_fault"])
def test_no_case_text_is_truncated(cases, field):
    """Catches copy-paste truncation, which silently makes a case unusable."""
    bad = [c["case_id"] for c in cases
           if str(c[field]).rstrip().endswith(("...", "…", ",", "and", "the", "to"))]
    assert not bad, f"{field} looks truncated in: {bad}"
