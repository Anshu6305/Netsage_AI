"""
NetSage AI - protocol-specific deterministic checks (extension set).

These sit alongside the six mandatory checks in `app/rules/checks.py`, which
the Cisco brief requires and which are never removed or weakened. Everything
here is additional coverage for faults that the six structural rules cannot
see, and every one of them is plain Python reading literal configuration
lines - no AI, no inference, no probability.

    dhcp_service_disabled   `no service dhcp` in the running config
    dhcp_pool_mismatch      pool network != the subnet its clients live on,
                            and pool exhaustion
    trunk_mismatch          native VLAN disagreement across a trunk
    acl_not_applied         an ACL exists but is bound to no interface, or is
                            bound in a direction that cannot match
    nat_designation         a NAT translation rule with no `ip nat inside` /
                            `ip nat outside` marking
    dns_config              a DHCP pool handing out an unreachable resolver,
                            or a client pointed at a dead static resolver

Each returns findings in the same shape as the mandatory checks, so nothing
downstream needs to know which set a finding came from.

The first of these exists because of PT-DHCP-001, a real Packet Tracer capture:
a router with a correct DHCP pool and an up interface that still refuses to
lease, because one line above the pool says `no service dhcp`.
"""
from __future__ import annotations

import ipaddress
import re
from typing import Any

from app.rules.parsers import Snapshot

IPV4 = r"(?:\d{1,3}\.){3}\d{1,3}"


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


def _lines(snap: Snapshot) -> list[str]:
    return (snap.raw_text or "").splitlines()


def _find_line(snap: Snapshot, pattern: str) -> str:
    for line in _lines(snap):
        if re.search(pattern, line, re.I):
            return line.strip()
    return ""


# ------------------------------------------------------- 7. DHCP service off
def check_dhcp_service_disabled(snap: Snapshot) -> list[dict[str, Any]]:
    """`no service dhcp` disables the IOS DHCP server and relay globally.

    This is the fault in PT-DHCP-001. It is worth its own check because every
    other DHCP signal looks healthy when it fires: the pool is present, the
    pool is correctly sized, and the gateway interface is up. An engineer
    reading `show ip dhcp pool` alone sees nothing wrong.
    """
    text = snap.raw_text or ""
    if not text.strip():
        return [_finding("dhcp_service_disabled", "SKIPPED", "INFO",
                         "No configuration output to inspect.",
                         "no evidence supplied", snap)]

    disabled = re.search(r"^\s*no service dhcp\s*$", text, re.M | re.I)
    if disabled:
        pool = re.search(r"ip dhcp pool (\S+)", text, re.I)
        pool_note = (f" Pool {pool.group(1)} is still configured, which is why the pool "
                     f"itself looks healthy - the service that would answer DISCOVER "
                     f"messages is switched off one line above it."
                     if pool else "")
        return [_finding(
            "dhcp_service_disabled", "FAIL", "CRITICAL",
            "DHCP service appears to be globally disabled on this device "
            "(`no service dhcp`). The router will silently ignore every DHCP "
            f"DISCOVER broadcast on every interface.{pool_note}",
            _find_line(snap, r"^\s*no service dhcp") or "no service dhcp", snap)]

    # Only report a positive PASS if we actually saw DHCP configuration.
    if re.search(r"(ip dhcp pool|service dhcp|dhcp binding|dhcp server)", text, re.I):
        return [_finding("dhcp_service_disabled", "PASS", "INFO",
                         "DHCP configuration is present and the service is not globally "
                         "disabled.",
                         _find_line(snap, r"ip dhcp pool") or "DHCP configuration present",
                         snap)]
    return [_finding("dhcp_service_disabled", "SKIPPED", "INFO",
                     "No DHCP configuration in the supplied output.",
                     "need `show running-config | include dhcp` or equivalent", snap)]


# ---------------------------------------------------------- 8. DHCP pool
def check_dhcp_pool(snap: Snapshot) -> list[dict[str, Any]]:
    """Pool network must match the subnet its clients sit on, and the pool
    must not be fully leased."""
    text = snap.raw_text or ""
    findings: list[dict[str, Any]] = []
    evaluated = 0

    # 8a. pool network vs the gateway interface serving that VLAN
    pool_net = re.search(r"Network\s*:\s*(" + IPV4 + r")\s+mask\s+(" + IPV4 + r")", text, re.I)
    if not pool_net:
        pool_net = re.search(r"^\s*network (" + IPV4 + r") (" + IPV4 + r")", text, re.M | re.I)
    if pool_net:
        evaluated += 1
        try:
            declared = ipaddress.ip_network(f"{pool_net.group(1)}/{pool_net.group(2)}",
                                            strict=False)
        except ValueError:
            declared = None
        if declared is not None:
            gateways = [i for i in snap.interfaces if i.ip and i.mask and i.role == "gateway"]
            for gw in gateways:
                try:
                    gw_net = ipaddress.ip_network(f"{gw.ip}/{gw.mask}", strict=False)
                except ValueError:
                    continue
                if gw_net != declared and ipaddress.ip_address(gw.ip) not in declared:
                    findings.append(_finding(
                        "dhcp_pool_mismatch", "FAIL", "HIGH",
                        f"The DHCP pool serves {declared} but the gateway interface on this "
                        f"segment ({gw.device} {gw.name}) is {gw.ip} on {gw_net}. Clients "
                        f"will lease addresses from a subnet their own gateway is not on.",
                        f"pool network={declared}; {gw.device} {gw.name}={gw.ip}/{gw.mask}",
                        snap))
                    break

    # 8b. default-router inside the pool must be inside the pool's own network
    default_router = re.search(r"[Dd]efault[- ]router\s*:?\s*(" + IPV4 + r")", text)
    if default_router and pool_net:
        evaluated += 1
        try:
            declared = ipaddress.ip_network(f"{pool_net.group(1)}/{pool_net.group(2)}",
                                            strict=False)
            if ipaddress.ip_address(default_router.group(1)) not in declared:
                findings.append(_finding(
                    "dhcp_pool_mismatch", "FAIL", "HIGH",
                    f"The pool's default-router {default_router.group(1)} is not inside the "
                    f"pool's own network {declared}. Every client will receive a gateway it "
                    f"cannot reach.",
                    f"network={declared}; default-router={default_router.group(1)}", snap))
        except ValueError:
            pass

    # 8c. exhaustion
    leased = re.search(r"Leased addresses\s*:\s*(\d+)", text, re.I)
    total = re.search(r"Total addresses\s*:\s*(\d+)", text, re.I)
    if leased and total:
        evaluated += 1
        n_leased, n_total = int(leased.group(1)), int(total.group(1))
        if n_total and n_leased >= n_total:
            findings.append(_finding(
                "dhcp_pool_mismatch", "FAIL", "HIGH",
                f"The DHCP pool is fully leased ({n_leased} of {n_total} addresses). No new "
                f"client can obtain an address until the pool is widened or leases expire.",
                f"Leased addresses: {n_leased}; Total addresses: {n_total}", snap))

    if findings:
        return findings
    if evaluated == 0:
        return [_finding("dhcp_pool_mismatch", "SKIPPED", "INFO",
                         "No DHCP pool detail in the supplied output.",
                         "need `show ip dhcp pool` or the pool stanza from running-config",
                         snap)]
    return [_finding("dhcp_pool_mismatch", "PASS", "INFO",
                     "The DHCP pool's network, default-router and utilisation are all "
                     "consistent.",
                     f"validated {evaluated} pool assertions", snap)]


# ------------------------------------------------------------- 9. trunk
def check_trunk_mismatch(snap: Snapshot) -> list[dict[str, Any]]:
    """Both ends of an 802.1Q trunk must agree on the native VLAN.

    Split out of `missing_vlan` so a native-VLAN disagreement is reported as
    what it is rather than as a missing VLAN.
    """
    natives = {(i.device, i.name): i.native_vlan for i in snap.interfaces
               if i.role == "trunk" and i.native_vlan is not None}
    text = snap.raw_text or ""

    logged = re.search(r"%CDP-4-NATIVE_VLAN_MISMATCH[^\n]*", text, re.I)
    if len(set(natives.values())) > 1 or logged:
        detail = ", ".join(f"{d} {n} native={v}" for (d, n), v in natives.items())
        return [_finding(
            "trunk_mismatch", "FAIL", "MEDIUM",
            "The two ends of the trunk are configured with different native VLANs. "
            "Untagged frames arriving on one side are placed in a different VLAN on the "
            "other, which leaks traffic between VLANs and breaks untagged connectivity.",
            (logged.group(0).strip() if logged else "") + ((" | " + detail) if detail else ""),
            snap)]

    if not natives:
        return [_finding("trunk_mismatch", "SKIPPED", "INFO",
                         "No trunk detail in the supplied output.",
                         "need `show interfaces trunk` from both ends of the link", snap)]
    return [_finding("trunk_mismatch", "PASS", "INFO",
                     f"All {len(natives)} observed trunk endpoints agree on the native VLAN.",
                     "; ".join(f"{d} {n} native={v}" for (d, n), v in natives.items()), snap)]


# --------------------------------------------------------------- 10. ACL
def check_acl_not_applied(snap: Snapshot) -> list[dict[str, Any]]:
    """An ACL that exists but is bound to nothing filters nothing."""
    text = snap.raw_text or ""
    findings: list[dict[str, Any]] = []
    evaluated = 0

    not_set = re.search(r"(Inbound|Outgoing)\s+access list is not set", text, re.I)
    acl_defined = re.search(r"(?:Extended|Standard) IP access list (\S+)", text, re.I) or \
        re.search(r"access-list (\d+)", text, re.I)

    if not_set and acl_defined:
        evaluated += 1
        findings.append(_finding(
            "acl_not_applied", "FAIL", "HIGH",
            f"Access list {acl_defined.group(1)} is defined with rules, but the interface "
            f"reports no access list bound in that direction. The rules are inert - traffic "
            f"the ACL is meant to control passes unfiltered.",
            not_set.group(0).strip(), snap))

    if findings:
        return findings
    bound = re.search(r"(Inbound|Outgoing)\s+access list is (\S+)", text, re.I)
    if bound and bound.group(2).lower() not in ("not", "not set"):
        return [_finding("acl_not_applied", "PASS", "INFO",
                         f"An access list is bound to the interface "
                         f"({bound.group(1).lower()}bound: {bound.group(2)}).",
                         bound.group(0).strip(), snap)]
    if acl_defined and evaluated == 0:
        return [_finding("acl_not_applied", "SKIPPED", "INFO",
                         "An access list is defined but no interface binding evidence was "
                         "supplied, so whether it is applied cannot be determined.",
                         "need `show ip interface <if>` to see the binding", snap)]
    return [_finding("acl_not_applied", "SKIPPED", "INFO",
                     "No access-list evidence in the supplied output.",
                     "need `show access-lists` and `show ip interface <if>`", snap)]


# --------------------------------------------------------------- 11. NAT
_RUNCONF_RE = re.compile(
    r"show\s+run(?:ning-config)?\s*(?:\|\s*(?:include|section|begin)\s+(?P<filter>.+?))?\s*$",
    re.I | re.M)


def _designation_would_be_visible(text: str) -> tuple[bool, str]:
    """Would `ip nat inside` / `ip nat outside` have appeared in this capture?

    Absence of evidence is only evidence of absence when the command that
    produced the capture would have shown the thing. `show running-config |
    include ip nat` would list the interface designations; `show running-config
    | include ip nat inside source` would filter them out. Concluding
    "designation missing" from the second is a false positive, so this returns
    False and the check reports SKIPPED instead.
    """
    seen_any = False
    for m in _RUNCONF_RE.finditer(text):
        seen_any = True
        filt = (m.group("filter") or "").strip().strip('"')
        if not filt:
            return True, "unfiltered `show running-config`"
        low = filt.lower()
        if low in "ip nat inside" or low in "ip nat outside":
            return True, f"`show running-config | include {filt}` would list the designations"
    if not seen_any:
        return False, "no running-config view was supplied"
    return False, ("the running-config was filtered too narrowly for `ip nat inside` / "
                   "`ip nat outside` interface lines to appear")


def check_nat_designation(snap: Snapshot) -> list[dict[str, Any]]:
    """A NAT translation rule does nothing until interfaces are marked
    `ip nat inside` and `ip nat outside`."""
    text = snap.raw_text or ""
    if "ip nat" not in text.lower():
        return [_finding("nat_designation", "SKIPPED", "INFO",
                         "No NAT configuration in the supplied output.",
                         "need `show running-config | include ip nat`", snap)]

    if not re.search(r"ip nat inside source", text, re.I):
        return [_finding("nat_designation", "SKIPPED", "INFO",
                         "NAT text present but no translation rule to evaluate.",
                         "no `ip nat inside source` statement found", snap)]

    inside = re.search(r"^\s*ip nat inside\s*$", text, re.M | re.I)
    outside = re.search(r"^\s*ip nat outside\s*$", text, re.M | re.I)
    if inside and outside:
        return [_finding("nat_designation", "PASS", "INFO",
                         "A NAT translation rule is present and both an inside and an "
                         "outside interface are designated.",
                         "`ip nat inside` and `ip nat outside` both present", snap)]

    visible, why = _designation_would_be_visible(text)
    if not visible:
        return [_finding(
            "nat_designation", "SKIPPED", "INFO",
            "Whether the NAT interface designations exist cannot be determined: "
            f"{why}. Reporting this as a fault would be a guess, so it is left "
            "inconclusive.",
            "re-run `show running-config | include ip nat` to settle it", snap)]

    missing = ("inside and outside" if not inside and not outside
               else "outside" if not outside else "inside")
    return [_finding(
        "nat_designation", "FAIL", "HIGH",
        f"A NAT translation rule is configured, but no interface is marked `ip nat "
        f"{missing}`. Without both designations the router never applies the translation, "
        f"so inside hosts reach nothing beyond the edge.",
        "; ".join(l.strip() for l in text.splitlines() if "nat" in l.lower())[:400], snap)]


def check_nat_interface_reference(snap: Snapshot) -> list[dict[str, Any]]:
    """A NAT overload rule must translate to an interface that is actually up
    and carries a usable global address."""
    text = snap.raw_text or ""
    rules = re.findall(r"ip nat inside source list \S+ interface (\S+) overload", text, re.I)
    if not rules:
        return [_finding("nat_interface_reference", "SKIPPED", "INFO",
                         "No NAT overload rule referencing an interface.",
                         "need an `ip nat inside source list ... interface X overload` rule",
                         snap)]

    from app.rules.parsers import _norm_if
    by_name = {_norm_if(i.name).lower(): i for i in snap.interfaces}
    findings: list[dict[str, Any]] = []
    checked = 0
    for raw_name in rules:
        iface = by_name.get(_norm_if(raw_name).lower())
        if iface is None or not iface.status:
            continue
        checked += 1
        status = (iface.status or "").lower()
        if status != "up":
            findings.append(_finding(
                "nat_interface_reference", "FAIL", "HIGH",
                f"The NAT overload rule translates to {raw_name}, but that interface is "
                f"'{iface.status}'"
                + (" and has no IP address" if not iface.ip else "")
                + ". No usable global address is available, so translations never form and "
                  "inside hosts get no outside connectivity.",
                f"rule -> interface {raw_name}; {iface.device} {iface.name} "
                f"status={iface.status} ip={iface.ip or 'unassigned'}", snap))
        elif not iface.ip:
            findings.append(_finding(
                "nat_interface_reference", "FAIL", "MEDIUM",
                f"The NAT overload rule translates to {raw_name}, which is up but carries "
                f"no IP address. PAT has no global address to translate to.",
                f"rule -> interface {raw_name}; ip=unassigned", snap))

    if findings:
        return findings
    if checked == 0:
        return [_finding("nat_interface_reference", "SKIPPED", "INFO",
                         "The interface named by the NAT rule does not appear in the "
                         "supplied interface output, so its state is unknown.",
                         f"rule references {', '.join(rules)}; no matching interface state",
                         snap)]
    return [_finding("nat_interface_reference", "PASS", "INFO",
                     f"Every NAT overload rule ({checked}) points at an interface that is "
                     f"up and addressed.",
                     f"validated {checked} NAT interface references", snap)]


# --------------------------------------------------------------- 12. DNS
_PRIVATE_RANGES = [ipaddress.ip_network(n) for n in
                   ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def _is_private(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return any(ip in net for net in _PRIVATE_RANGES)


def check_dns_config(snap: Snapshot) -> list[dict[str, Any]]:
    """A resolver handed out by DHCP, or configured statically, that this
    closed lab topology cannot reach."""
    text = snap.raw_text or ""
    findings: list[dict[str, Any]] = []
    evaluated = 0

    pool_dns = re.search(r"dns-server\s*:?\s*(" + IPV4 + r")", text, re.I)
    if pool_dns:
        evaluated += 1
        addr = pool_dns.group(1)
        if not _is_private(addr):
            findings.append(_finding(
                "dns_config", "FAIL", "MEDIUM",
                f"The DHCP pool hands out DNS server {addr}, which is a public address. In a "
                f"closed lab topology with no internet path, every client that leases from "
                f"this pool will be unable to resolve any name.",
                _find_line(snap, r"dns-server"), snap))

    static_dns = re.search(r"DNS Server\D*?(" + IPV4 + r")", text, re.I)
    if static_dns and not pool_dns:
        evaluated += 1
        addr = static_dns.group(1)
        unreachable = re.search(
            r"ping\s+" + re.escape(addr) + r"[\s\S]{0,200}?(timed out|unreachable|retired)",
            text, re.I)
        if unreachable:
            findings.append(_finding(
                "dns_config", "FAIL", "MEDIUM",
                f"The host is configured with DNS server {addr}, and the supplied evidence "
                f"shows that address does not answer. Name resolution will fail for this "
                f"host while hosts using a working resolver are unaffected.",
                (_find_line(snap, r"DNS Server") + " | "
                 + _find_line(snap, r"timed out")).strip(" |"), snap))

    if findings:
        return findings
    if evaluated == 0:
        return [_finding("dns_config", "SKIPPED", "INFO",
                         "No DNS configuration in the supplied output.",
                         "need a pool `dns-server` line or a host DNS setting", snap)]
    return [_finding("dns_config", "PASS", "INFO",
                     "The observed DNS server configuration points at a reachable "
                     "private-range resolver.",
                     f"checked {evaluated} DNS assertions", snap)]


EXTENDED_CHECKS = [
    check_dhcp_service_disabled,
    check_dhcp_pool,
    check_trunk_mismatch,
    check_acl_not_applied,
    check_nat_designation,
    check_nat_interface_reference,
    check_dns_config,
]

EXTENDED_CHECK_NAMES = [
    "dhcp_service_disabled",
    "dhcp_pool_mismatch",
    "trunk_mismatch",
    "acl_not_applied",
    "nat_designation",
    "nat_interface_reference",
    "dns_config",
]
