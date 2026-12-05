"""
NetSage AI - automated triage grader.

Compares a diagnosis against the case's known-correct `expected_fault` and
proposes a review outcome. This is *triage*, not review: it narrows what a
human has to look at, and it is labelled `auto-triage` everywhere it is
stored so it can never be mistaken for a human decision.

Method (deliberately simple and inspectable, not a model)
--------------------------------------------------------
1. Concept keys. Each fault family has a small set of discriminating terms
   (e.g. "native vlan", "helper-address", "passive-interface"). The
   expected fault and the AI root cause are each reduced to the set of
   concept keys they contain.
2. Verdict:
     CORRECT      the AI hit every concept key the expected fault carries
     PARTIAL      overlapping keys, but the AI added or missed one
     INCORRECT    no concept-key overlap, or the AI named a different fault
     ABSTAINED    the AI reported insufficient evidence (this is counted
                  separately - an honest abstention is not the same kind of
                  failure as a confident wrong answer)
3. Proposed outcome: CORRECT -> Accepted, PARTIAL -> Edited,
   INCORRECT/ABSTAINED -> Rejected.

Limitations are real and are stated in docs/LIMITATIONS.md: keyword
overlap can mark a correctly-worded-but-differently-phrased diagnosis as
PARTIAL. That is why the human review step exists and why the dashboard
separates "AI first-pass agreement (auto-graded)" from "human review
outcome".
"""
from __future__ import annotations

import re
from typing import Any

# concept key -> patterns that indicate it
CONCEPT_KEYS: dict[str, list[str]] = {
    "vlan_missing_db": [r"not (?:exist|present|in).{0,25}vlan database",
                        r"vlan database", r"vlan \d+ does not exist",
                        r"vlan \d+ is not present"],
    "vlan_trunk_allowed": [r"allowed[- ]vlan", r"allowed on trunk", r"pruned at the trunk"],
    "vlan_native": [r"native vlan"],
    "vlan_access_wrong": [r"assigned to vlan \d+ instead", r"statically (?:set|assigned) to "
                          r"(?:access )?vlan", r"wrong vlan"],
    "gateway_wrong": [r"default gateway.{0,40}(?:does not match|mismatch|wrong|incorrect)",
                      r"gateway.{0,30}not match"],
    "iface_shutdown": [r"administratively (?:shut ?down|down)", r"\bshut ?down\b"],
    "duplicate_ip": [r"duplicate (?:ip|address)", r"ip(?:v4)? (?:address )?conflict",
                     r"same ip(?:v4)? address", r"duplicating .{0,30}address",
                     r"two devices .{0,40}same"],
    "mask_wrong": [r"subnet mask", r"mask mismatch", r"/2[0-9]\b.{0,20}mask"],
    "dhcp_pool_size": [r"pool.{0,40}(?:exhausted|too small|out of address|fully leased)",
                       r"no free address", r"ran out of (?:leases|addresses)",
                       r"leases.{0,20}exhaust", r"too small for the number of"],
    "dhcp_pool_network": [r"pool.{0,40}network statement", r"network statement.{0,40}pool",
                          r"pool.{0,30}(?:does not match|wrong).{0,30}subnet"],
    "dhcp_helper": [r"helper-address", r"dhcp relay"],
    "dhcp_service": [r"no service dhcp", r"dhcp service.{0,20}disabled"],
    "dns_via_dhcp": [r"dns-server", r"dns server.{0,30}(?:pool|dhcp)",
                     r"dhcp.{0,30}dns"],
    "dns_static": [r"static(?:ally)?[^.]{0,40}dns", r"stale.{0,20}dns",
                   r"dns[^.]{0,40}static"],
    "dns_record": [r"a record", r"dns zone", r"resolves? to the (?:old|wrong)"],
    "acl_blocking_dns": [r"acl.{0,40}(?:dns|port 53)", r"port 53"],
    "route_missing": [r"no route", r"missing (?:static )?route", r"route.{0,20}absent"],
    "route_nexthop": [r"next[- ]hop"],
    "ospf_area": [r"area \d", r"different.{0,20}area", r"area mismatch"],
    "ospf_passive": [r"passive[- ]interface"],
    "acl_missing_permit": [r"no (?:rule|entry|statement) permitting", r"implicit deny",
                           r"missing permit"],
    "acl_direction": [r"wrong direction", r"applied (?:in|as) (?:out|in)bound",
                      r"outbound.{0,25}instead", r"applied\s+`?out`?\s+.{0,20}instead of",
                      r"\bin\b.{0,10}rather than.{0,10}\bout\b"],
    "acl_order": [r"\border(?:ing|ed)?\b", r"sequence", r"precede", r"first line evaluated",
                  r"reorder"],
    "acl_not_applied": [r"never (?:been )?(?:applied|bound)", r"not applied to",
                        r"access list is not set", r"was not applied",
                        r"exists .{0,40}but .{0,30}(?:never|not) .{0,20}applied"],
    "acl_wrong_iface": [r"wrong interface", r"applied to the wrong"],
    "nat_inside_outside": [r"`?ip nat (?:inside|outside)`? (?:designation|is missing|missing)",
                           r"inside/outside", r"interface designation",
                           r"interfaces? (?:are|is) not marked",
                           r"missing.{0,25}ip nat (?:inside|outside)",
                           r"neither `?ip nat inside`? nor",
                           r"nat never (?:triggers|engages|applies)"],
    "nat_wildcard": [r"wildcard"],
    "nat_port_conflict": [r"port conflict", r"same outside address", r"same (?:outside )?port",
                          r"static nat.{0,30}conflict", r"shadows?/?conflicts?"],
    "nat_wrong_iface": [r"wrong outside interface", r"references? the wrong interface",
                        r"points at (?:the wrong |)\S*(?:serial|gigabit|fast)\S*",
                        r"interface[^.]{0,60}instead of the (?:active|live)",
                        r"translates to \S+[^.]{0,40}(?:down|not the one)"],
    "wifi_psk": [r"passphrase", r"pre-shared", r"wpa", r"psk"],
    "wifi_ssid_name": [r"ssid.{0,40}(?:does not (?:exactly )?match|typo|mismatch)",
                       r"case.{0,20}(?:and )?(?:hyphen|underscore)"],
    "wifi_ssid_vlan": [r"ssid.{0,40}(?:bound|mapped)\s+to\s+(?:the\s+same\s+)?vlan",
                       r"vlan \d+ \(guest\)", r"vlan binding"],
    "wifi_isolation": [r"isolat", r"guest.{0,30}internal"],
}

ABSTAIN_MARKERS = [
    "insufficient evidence", "not enough evidence", "cannot determine",
    "unable to determine", "no known fault signature matched",
]


def concept_keys(text: str) -> set[str]:
    blob = (text or "").lower()
    keys = set()
    for key, patterns in CONCEPT_KEYS.items():
        if any(re.search(p, blob) for p in patterns):
            keys.add(key)
    return keys


def is_abstention(root_cause: str) -> bool:
    blob = (root_cause or "").lower()
    return any(marker in blob for marker in ABSTAIN_MARKERS)


def grade(ai_root_cause: str, expected_fault: str) -> dict[str, Any]:
    """Grade one diagnosis. Returns verdict, proposed outcome and reasoning."""
    if is_abstention(ai_root_cause):
        return {
            "verdict": "ABSTAINED",
            "proposed_status": "Rejected",
            "expected_keys": sorted(concept_keys(expected_fault)),
            "ai_keys": [],
            "matched_keys": [],
            "reason": "The AI reported insufficient evidence rather than naming a root "
                      "cause. Honest, but it does not resolve the case, so a human must "
                      "take it forward.",
        }

    expected = concept_keys(expected_fault)
    got = concept_keys(ai_root_cause)
    matched = expected & got
    extra = got - expected

    if not expected:
        return {
            "verdict": "UNGRADEABLE",
            "proposed_status": "Rejected",
            "expected_keys": [], "ai_keys": sorted(got), "matched_keys": [],
            "reason": "The expected fault text contains no recognised concept key, so the "
                      "automated grader cannot judge this case. A human must grade it.",
        }

    if matched == expected and not extra:
        verdict, status = "CORRECT", "Accepted"
        reason = (f"The AI named every concept the expected fault carries "
                  f"({', '.join(sorted(expected))}) and introduced none beyond it.")
    elif matched and extra:
        verdict, status = "PARTIAL", "Edited"
        reason = (f"The AI matched {', '.join(sorted(matched))} but also asserted "
                  f"{', '.join(sorted(extra))}, which the expected fault does not. The "
                  f"direction is right; the detail needs correcting.")
    elif matched:
        verdict, status = "PARTIAL", "Edited"
        missing = expected - matched
        reason = (f"The AI matched {', '.join(sorted(matched))} but missed "
                  f"{', '.join(sorted(missing))}.")
    else:
        verdict, status = "INCORRECT", "Rejected"
        reason = (f"No overlap: the expected fault is about "
                  f"{', '.join(sorted(expected))} while the AI diagnosed "
                  f"{', '.join(sorted(got)) or 'something with no recognised concept key'}. "
                  f"Following this diagnosis would send an engineer to the wrong device.")

    return {
        "verdict": verdict,
        "proposed_status": status,
        "expected_keys": sorted(expected),
        "ai_keys": sorted(got),
        "matched_keys": sorted(matched),
        "reason": reason,
    }
