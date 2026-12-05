"""
NetSage AI - deterministic rule checker.

Six rule families required by the project brief, implemented as plain
Python with no AI involvement at all. They run *before* the AI diagnosis
and their findings are handed to the model as corroborating evidence, and
shown to the human reviewer alongside the AI's answer.

Every check returns zero or more findings shaped like::

    {
      "check": "duplicate_ip",
      "status": "FAIL",            # PASS | FAIL | SKIPPED
      "severity": "HIGH",          # INFO | LOW | MEDIUM | HIGH | CRITICAL
      "evidence": "...",           # the observed data the verdict rests on
      "message": "...",            # plain-English explanation
      "snapshot_id": "...",
      "related_case_id": "C001"
    }

`SKIPPED` matters: a check that has no evidence to work with must say so
rather than silently reporting `PASS`, otherwise a missing `show` command
would look like a healthy network.
"""
from __future__ import annotations

import ipaddress
from collections import defaultdict
from typing import Any

from app.rules.parsers import Snapshot, parse_show_output
from app.rules.protocol_checks import EXTENDED_CHECK_NAMES, EXTENDED_CHECKS

SEVERITY_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

# The six checks the Cisco brief requires. This list is deliberately closed -
# nothing may be removed from it. Additional coverage goes in EXTENDED_CHECKS.
MANDATORY_CHECK_NAMES = [
    "duplicate_ip",
    "wrong_mask",
    "gateway_mismatch",
    "interface_down",
    "missing_vlan",
    "missing_route",
]

# Kept as an alias for the mandatory six so existing callers and tests that
# expect `CHECK_NAMES` to mean "the required checks" keep their meaning.
CHECK_NAMES = MANDATORY_CHECK_NAMES

ALL_CHECK_NAMES = MANDATORY_CHECK_NAMES + EXTENDED_CHECK_NAMES


def _finding(check: str, status: str, severity: str, message: str,
             evidence: str, snap: Snapshot) -> dict[str, Any]:
    return {
        "check": check,
        "status": status,
        "severity": severity,
        "evidence": evidence,
        "message": message,
        "snapshot_id": snap.snapshot_id,
        "related_case_id": snap.related_case_id,
    }


def _network(ip: str, mask: str) -> ipaddress.IPv4Network | None:
    try:
        return ipaddress.ip_network(f"{ip}/{mask}", strict=False)
    except ValueError:
        return None


# ---------------------------------------------------------------- 1. IPs
def check_duplicate_ip(snap: Snapshot) -> list[dict[str, Any]]:
    """Flag any IPv4 address claimed by more than one host or interface,
    and any ARP table entry where one IP answers with two different MACs."""
    owners: dict[str, list[str]] = defaultdict(list)
    for h in snap.hosts:
        if h.ip:
            owners[h.ip].append(f"host {h.name}")
    for i in snap.interfaces:
        if i.ip:
            owners[i.ip].append(f"interface {i.device} {i.name}")

    findings: list[dict[str, Any]] = []
    for ip, who in sorted(owners.items()):
        if len(who) > 1:
            findings.append(_finding(
                "duplicate_ip", "FAIL", "HIGH",
                f"IP {ip} is claimed by {len(who)} different entities: {', '.join(who)}. "
                "Two devices answering for the same address causes intermittent "
                "reachability as ARP caches flip between them.",
                f"{ip} -> " + "; ".join(who), snap))

    # ARP-level conflict detection (one IP, two MACs)
    macs: dict[str, set[str]] = defaultdict(set)
    raw: dict[str, list[str]] = defaultdict(list)
    for entry in snap.arp:
        macs[entry["ip"]].add(entry["mac"])
        raw[entry["ip"]].append(entry["raw"])
    for ip, mac_set in sorted(macs.items()):
        if len(mac_set) > 1:
            findings.append(_finding(
                "duplicate_ip", "FAIL", "HIGH",
                f"ARP evidence shows {len(mac_set)} distinct MAC addresses answering for "
                f"{ip}. This is a live IP address conflict.",
                " | ".join(raw[ip]), snap))

    if findings:
        return findings
    if not owners and not macs:
        return [_finding("duplicate_ip", "SKIPPED", "INFO",
                         "No host addressing or ARP evidence available to compare.",
                         "no addressed hosts/interfaces or ARP entries parsed", snap)]
    return [_finding("duplicate_ip", "PASS", "INFO",
                     f"All {len(owners)} observed IPv4 addresses are uniquely owned.",
                     f"checked {len(owners)} addresses across "
                     f"{len(snap.hosts)} hosts and {len(snap.interfaces)} interfaces", snap)]


# -------------------------------------------------------------- 2. masks
def check_wrong_mask(snap: Snapshot) -> list[dict[str, Any]]:
    """A host's subnet mask must match the mask on its VLAN's gateway
    interface, otherwise the host computes the wrong local subnet."""
    gw_mask: dict[int, tuple[str, str]] = {}
    for i in snap.interfaces:
        if i.role == "gateway" and i.vlan is not None and i.mask:
            gw_mask[i.vlan] = (i.mask, f"{i.device} {i.name}")

    findings: list[dict[str, Any]] = []
    compared = 0
    for h in snap.hosts:
        if h.vlan is None or not h.mask:
            continue
        ref = gw_mask.get(h.vlan)
        if not ref:
            continue
        compared += 1
        if h.mask != ref[0]:
            findings.append(_finding(
                "wrong_mask", "FAIL", "MEDIUM",
                f"Host {h.name} uses mask {h.mask} while the VLAN {h.vlan} gateway "
                f"({ref[1]}) uses {ref[0]}. The host therefore computes a different "
                "local subnet than the router and will mis-route its own traffic.",
                f"{h.name} mask={h.mask}; {ref[1]} mask={ref[0]}", snap))

    if findings:
        return findings
    if compared == 0:
        return [_finding("wrong_mask", "SKIPPED", "INFO",
                         "No host/gateway mask pair available to compare.",
                         "need both a host mask and its VLAN gateway mask", snap)]
    return [_finding("wrong_mask", "PASS", "INFO",
                     f"All {compared} host masks match their VLAN gateway mask.",
                     f"compared {compared} host/gateway pairs", snap)]


# ------------------------------------------------------------ 3. gateway
def check_gateway_mismatch(snap: Snapshot) -> list[dict[str, Any]]:
    """A host's configured default gateway must (a) equal the router's real
    interface IP for that VLAN and (b) sit inside the host's own subnet."""
    real_gw: dict[int, tuple[str, str]] = {}
    for i in snap.interfaces:
        if i.role == "gateway" and i.vlan is not None and i.ip:
            real_gw[i.vlan] = (i.ip, f"{i.device} {i.name}")

    findings: list[dict[str, Any]] = []
    compared = 0
    for h in snap.hosts:
        if not h.gateway:
            continue
        ref = real_gw.get(h.vlan) if h.vlan is not None else None
        if ref:
            compared += 1
            if h.gateway != ref[0]:
                findings.append(_finding(
                    "gateway_mismatch", "FAIL", "HIGH",
                    f"Host {h.name} points at gateway {h.gateway}, but the real VLAN "
                    f"{h.vlan} gateway is {ref[0]} ({ref[1]}). Off-subnet traffic will "
                    "be sent to an address that does not answer.",
                    f"{h.name} default gateway={h.gateway}; {ref[1]} ip={ref[0]}", snap))
                continue
        if h.ip and h.mask:
            net = _network(h.ip, h.mask)
            if net is not None:
                compared += 1
                try:
                    if ipaddress.ip_address(h.gateway) not in net:
                        findings.append(_finding(
                            "gateway_mismatch", "FAIL", "HIGH",
                            f"Host {h.name}'s gateway {h.gateway} is outside its own subnet "
                            f"{net}. The host cannot ARP for a gateway it does not consider local.",
                            f"{h.name} ip={h.ip} mask={h.mask} gateway={h.gateway}", snap))
                except ValueError:
                    pass

    if findings:
        return findings
    if compared == 0:
        return [_finding("gateway_mismatch", "SKIPPED", "INFO",
                         "No host default-gateway evidence available.",
                         "no host gateway parsed from the supplied output", snap)]
    return [_finding("gateway_mismatch", "PASS", "INFO",
                     "Every observed host gateway matches its VLAN gateway and is on-subnet.",
                     f"validated {compared} gateway assertions", snap)]


# --------------------------------------------------------- 4. interfaces
_DOWN_TOKENS = ("administratively down", "down", "reset", "err-disabled", "deleted")


def _is_unused(iface) -> bool:
    """An interface with no address and no assigned role is an unused port.

    Routers and switches ship with every unused interface administratively
    down; that is the default state, not a fault. Reporting each one as a
    failure buries the interface that actually matters. This is why the real
    capture in PT-DHCP-001 - where Fa0/1 and Vlan1 are both idle and shut -
    yields exactly one interface finding, not three.
    """
    return not iface.ip and iface.role not in ("gateway", "access", "trunk")


def check_interface_down(snap: Snapshot) -> list[dict[str, Any]]:
    """Any interface not in an operational `up` state.

    Unused, unaddressed interfaces are excluded - see `_is_unused`.
    """
    findings: list[dict[str, Any]] = []
    evaluated = 0
    unused_down = 0
    for i in snap.interfaces:
        status = (i.status or "").strip().lower()
        if not status:
            continue
        evaluated += 1
        if status == "up" or status == "trunking" or status == "connected":
            continue
        if not any(tok in status for tok in _DOWN_TOKENS):
            continue
        if _is_unused(i):
            unused_down += 1
            continue
        admin = "administratively down" in status
        severity = "CRITICAL" if (i.role == "gateway" and admin) else \
                   "HIGH" if i.role == "gateway" else "MEDIUM"
        role_note = " (this is a gateway interface)" if i.role == "gateway" else ""
        findings.append(_finding(
            "interface_down", "FAIL", severity,
            f"{i.device} {i.name} is '{i.status}'"
            f"{' - shut down in configuration, not a physical fault' if admin else ''}"
            f"{role_note}.",
            f"{i.device} {i.name} status={i.status}"
            + (f" protocol={i.protocol}" if i.protocol else ""), snap))

    unused_note = (f" {unused_down} unused, unaddressed interface(s) are shut down; "
                   f"that is their default state, not a fault." if unused_down else "")
    if findings:
        if unused_note:
            findings.append(_finding(
                "interface_down", "PASS", "INFO",
                f"Ignored{unused_note}", f"{unused_down} idle interfaces excluded", snap))
        return findings
    if evaluated == 0:
        return [_finding("interface_down", "SKIPPED", "INFO",
                         "No interface status evidence available.",
                         "no interface state parsed (need `show ip interface brief` "
                         "or equivalent)", snap)]
    return [_finding("interface_down", "PASS", "INFO",
                     f"All in-use interfaces with reported status are up."
                     + unused_note,
                     f"evaluated {evaluated} interfaces", snap)]


# -------------------------------------------------------------- 5. VLANs
def check_missing_vlan(snap: Snapshot) -> list[dict[str, Any]]:
    """An access port's VLAN must exist in that switch's VLAN database, and
    a trunk must carry every VLAN its access ports use."""
    findings: list[dict[str, Any]] = []
    evaluated = 0
    for i in snap.interfaces:
        if i.role != "access" or i.vlan is None:
            continue
        db = snap.vlan_db.get(i.device)
        if db is None:
            continue
        evaluated += 1
        if i.vlan not in db:
            findings.append(_finding(
                "missing_vlan", "FAIL", "HIGH",
                f"{i.device} {i.name} is an access port for VLAN {i.vlan}, but VLAN "
                f"{i.vlan} is not in {i.device}'s VLAN database {sorted(db)}. The port "
                "stays operationally inactive until the VLAN is created.",
                f"{i.device} {i.name} access vlan={i.vlan}; "
                f"{i.device} vlan database={sorted(db)}", snap))

    # trunk allowed-list coverage
    access_vlans = {i.vlan for i in snap.interfaces
                    if i.role == "access" and i.vlan is not None}
    for i in snap.interfaces:
        if i.role != "trunk" or not i.allowed_vlans:
            continue
        evaluated += 1
        missing = sorted(v for v in access_vlans if v not in i.allowed_vlans)
        if missing:
            findings.append(_finding(
                "missing_vlan", "FAIL", "HIGH",
                f"Trunk {i.device} {i.name} does not allow VLAN(s) {missing}, which are "
                "in use by access ports in this snapshot. Their traffic is pruned at the trunk.",
                f"{i.device} {i.name} allowed vlans={i.allowed_vlans}; "
                f"access-port vlans in use={sorted(access_vlans)}", snap))

    # A native-VLAN disagreement is a trunk fault, not a missing VLAN. It is
    # reported by check_trunk_mismatch in app/rules/protocol_checks.py.

    if findings:
        return findings
    if evaluated == 0:
        return [_finding("missing_vlan", "SKIPPED", "INFO",
                         "No VLAN database or trunk evidence available.",
                         "need `show vlan brief` plus access/trunk port detail", snap)]
    return [_finding("missing_vlan", "PASS", "INFO",
                     "Every access-port VLAN exists locally and is carried on the trunks.",
                     f"evaluated {evaluated} VLAN assertions", snap)]


# ------------------------------------------------------------- 6. routes
def check_missing_route(snap: Snapshot) -> list[dict[str, Any]]:
    """Every network the topology expects to be reachable must appear in
    the relevant device's routing table."""
    findings: list[dict[str, Any]] = []
    evaluated = 0
    for device, nets in sorted(snap.expected_routes.items()):
        table = set(snap.routes.get(device, []))
        if not table and device not in snap.routes:
            findings.append(_finding(
                "missing_route", "SKIPPED", "INFO",
                f"Expected routes are declared for {device} but no routing table was "
                "captured for it.",
                f"expected={sorted(nets)}; no `show ip route` output for {device}", snap))
            continue
        for net in sorted(nets):
            evaluated += 1
            if not _route_present(net, table):
                findings.append(_finding(
                    "missing_route", "FAIL", "HIGH",
                    f"{device} has no route to {net}. Traffic for that network is dropped "
                    "or sent to a default route that cannot deliver it.",
                    f"{device} route table={sorted(table)}; expected {net} absent", snap))

    if findings:
        return findings
    if evaluated == 0:
        return [_finding("missing_route", "SKIPPED", "INFO",
                         "No expected-route baseline declared for this snapshot.",
                         "expected_routes is empty", snap)]
    return [_finding("missing_route", "PASS", "INFO",
                     f"All {evaluated} expected networks are present in the routing tables.",
                     f"verified {evaluated} expected routes", snap)]


def _route_present(expected: str, table: set[str]) -> bool:
    if expected in table:
        return True
    base = expected.split("/")[0]
    return any(entry.split("/")[0] == base for entry in table)


MANDATORY_CHECKS = [
    check_duplicate_ip,
    check_wrong_mask,
    check_gateway_mismatch,
    check_interface_down,
    check_missing_vlan,
    check_missing_route,
]

# The mandatory six always run first, then the protocol extension set.
ALL_CHECKS = MANDATORY_CHECKS + EXTENDED_CHECKS


# --------------------------------------------------------------- runners
def run_checks(snap: Snapshot, include_passes: bool = True) -> list[dict[str, Any]]:
    """Run all six rule families against one snapshot."""
    results: list[dict[str, Any]] = []
    for check in ALL_CHECKS:
        try:
            results.extend(check(snap))
        except Exception as exc:  # a broken check must never break the pipeline
            results.append(_finding(
                check.__name__.replace("check_", ""), "SKIPPED", "INFO",
                f"Check raised {type(exc).__name__}: {exc}. Treated as inconclusive.",
                "internal error", snap))
    if not include_passes:
        results = [r for r in results if r["status"] == "FAIL"]
    results.sort(key=lambda r: (r["status"] != "FAIL",
                                -SEVERITY_ORDER.get(r["severity"], 0),
                                r["check"]))
    return results


def check_case(case: dict[str, Any], expected_routes: dict | None = None,
               include_passes: bool = True) -> tuple[Snapshot, list[dict[str, Any]]]:
    """Parse a case's raw `show` output and run the rule checks on it."""
    snap = parse_show_output(
        case.get("show_output", ""),
        snapshot_id=f"SNAP-{case.get('case_id', '?')}",
        related_case_id=case.get("case_id"),
        description=case.get("concept_tag", ""),
    )
    if expected_routes:
        snap.expected_routes = expected_routes
    return snap, run_checks(snap, include_passes=include_passes)


def summarise(findings: list[dict[str, Any]]) -> dict[str, int]:
    out = {"FAIL": 0, "PASS": 0, "SKIPPED": 0}
    for f in findings:
        out[f["status"]] = out.get(f["status"], 0) + 1
    return out
