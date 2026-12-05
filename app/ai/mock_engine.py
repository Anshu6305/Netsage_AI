"""
NetSage AI - offline heuristic diagnosis engine (the "mock" provider).

WHAT THIS IS
------------
A deterministic, rule-and-keyword engine that reads a case's symptom,
topology note and `show` output and emits the same JSON schema a language
model is asked for. It exists so the full pipeline -- prompt assembly,
JSON validation, evidence grounding, human review, evaluation, dashboard
-- runs and is testable with no API key and no network.

WHAT THIS IS NOT
----------------
It is not a language model and must never be described as one. Its output
is labelled MOCK everywhere it surfaces, and any accuracy figure computed
from it is reported as "Mock/Test Evaluation", never as AI accuracy.

FAIRNESS
--------
The engine sees ONLY what a model would see: symptom, topology_note,
show_output, and the deterministic rule-checker findings. It never reads
`expected_fault`. That is deliberate -- an engine that peeked at the
answer key would make the evaluation numbers meaningless.

Signatures are ordered most-specific first. When nothing matches with
enough confidence the engine returns an explicit low-confidence
"insufficient evidence" answer and asks for a specific next command,
which is the behaviour the diagnosis prompt demands of a real model too.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

IPV4 = r"(?:\d{1,3}\.){3}\d{1,3}"


# --------------------------------------------------------------- signature
class Signature:
    def __init__(self, key: str, layer: str, confidence: str,
                 matcher: Callable[[str, dict], dict | None]) -> None:
        self.key = key
        self.layer = layer
        self.confidence = confidence
        self.matcher = matcher

    def apply(self, text: str, ctx: dict) -> dict | None:
        try:
            hit = self.matcher(text, ctx)
        except Exception:
            return None
        if not hit:
            return None
        hit.setdefault("osi_layer", self.layer)
        hit.setdefault("confidence", self.confidence)
        hit["signature"] = self.key
        return hit


def _line_containing(text: str, *needles: str) -> str:
    for line in text.splitlines():
        if all(n.lower() in line.lower() for n in needles):
            return line.strip()
    return ""


# ------------------------------------------------------------- signatures
def _m_vlan_inactive(text: str, ctx: dict) -> dict | None:
    m = re.search(r"Access Mode VLAN:\s*(\d+)\s*\(\s*Inactive\s*\)", text, re.I)
    if not m:
        return None
    vlan = m.group(1)
    return dict(
        root_cause=f"VLAN {vlan} is not present in the switch's VLAN database, so the "
                   f"access port assigned to it stays operationally inactive.",
        evidence=_line_containing(text, "Access Mode VLAN", "Inactive")
                 + " | " + (_line_containing(text, "show vlan brief") or
                            "show vlan brief does not list this VLAN"),
        next_command="show running-config | section vlan",
        fix_steps=[f"On the switch, enter global configuration mode.",
                   f"Create the VLAN: vlan {vlan}",
                   "Give it a name consistent with the site's naming standard.",
                   "Re-check `show vlan brief` - the access port should leave the "
                   "Inactive state."],
    )


def _m_native_vlan(text: str, ctx: dict) -> dict | None:
    if not re.search(r"NATIVE_VLAN_MISMATCH", text, re.I):
        natives = re.findall(r"trunking\s+(\d+)", text, re.I)
        if len(set(natives)) < 2:
            return None
    natives = re.findall(r"trunking\s+(\d+)", text, re.I)
    detail = "/".join(sorted(set(natives))) or "differing values"
    return dict(
        root_cause=f"The two ends of the trunk are configured with different native VLANs "
                   f"({detail}), so untagged frames are placed in different VLANs on each side.",
        evidence=(_line_containing(text, "NATIVE_VLAN_MISMATCH")
                  or "Native vlan columns differ between the two trunk endpoints"),
        next_command="show interfaces trunk (on both switches)",
        fix_steps=["Decide which native VLAN the link should use.",
                   "On the mismatched end: interface <trunk port> -> "
                   "switchport trunk native vlan <id>",
                   "Confirm both ends report the same Native vlan and the CDP mismatch "
                   "messages stop."],
    )


def _m_trunk_allowed(text: str, ctx: dict) -> dict | None:
    m = re.search(r"Vlans allowed on trunk\s*\n\s*(\S+)\s+([\d,\-]+)", text, re.I)
    if not m:
        return None
    allowed = {int(v) for chunk in m.group(2).split(",") if chunk.strip().isdigit()
               for v in [chunk.strip()]}
    used = {int(v) for v in re.findall(r"Access Mode VLAN:\s*(\d+)", text)}
    used |= {int(v) for v in re.findall(r"\bVLAN\s*(\d+)\b", ctx.get("topology_note", ""))}
    used |= {int(v) for v in re.findall(r"\bVLAN\s*(\d+)\b", ctx.get("symptom", ""))}
    missing = sorted(v for v in used if v and v not in allowed)
    if not missing:
        return None
    return dict(
        root_cause=f"VLAN {missing[0]} is not in the trunk's allowed-VLAN list, so its "
                   f"traffic is pruned at the trunk even though the VLAN exists locally.",
        evidence=f"'Vlans allowed on trunk' reads {m.group(2)} on {m.group(1)}; "
                 f"VLAN {missing[0]} is absent.",
        next_command="show interfaces trunk (on the far end of the same link)",
        fix_steps=[f"On the trunk port: switchport trunk allowed vlan add {missing[0]}",
                   "Repeat on the other end of the link if it is also restricted.",
                   "Verify with `show interfaces trunk` that the VLAN now appears in both "
                   "the allowed and the active list."],
    )


def _m_access_wrong_vlan(text: str, ctx: dict) -> dict | None:
    m = re.search(r"Access Mode VLAN:\s*(\d+)\s*\((?!\s*Inactive)([^)]*)\)", text, re.I)
    if not m:
        return None
    actual = int(m.group(1))
    intended = [int(v) for v in re.findall(r"VLAN\s*(\d+)", ctx.get("topology_note", ""))]
    intended = [v for v in intended if v != actual]
    if not intended:
        return None
    return dict(
        root_cause=f"The access port is statically assigned to VLAN {actual}, but the "
                   f"topology says this host belongs in VLAN {intended[0]}.",
        evidence=_line_containing(text, "Access Mode VLAN"),
        next_command="show mac address-table interface <port>",
        fix_steps=[f"On the switch: interface <port> -> switchport access vlan {intended[0]}",
                   "Release and renew the host's DHCP lease so it picks up an address in "
                   "the correct subnet.",
                   "Confirm with `show interfaces <port> switchport`."],
    )


def _m_admin_down(text: str, ctx: dict) -> dict | None:
    """An administratively shut interface that is actually in use.

    An unaddressed interface being shut is its factory default, not a fault -
    routers ship with every unused port that way. Matching on those was a real
    bug: on the PT-DHCP-001 capture it fired on the idle Fa0/1 and buried the
    actual `no service dhcp` fault. So this only fires on an interface that
    carries an IP address.
    """
    line = ""
    for candidate in text.splitlines():
        if "administratively down" not in candidate.lower():
            continue
        if re.search(IPV4, candidate):
            line = candidate.strip()
            break
    if not line:
        return None
    m = re.match(r"(\S+)\s+(" + IPV4 + r"|unassigned)", line)
    iface = m.group(1) if m else "the affected interface"
    return dict(
        root_cause=f"{iface} is administratively shut down in the configuration, so every "
                   f"host that depends on it loses reachability. This is a configuration "
                   f"state, not a physical fault.",
        evidence=line,
        next_command=f"show running-config interface {iface}",
        fix_steps=[f"Enter interface configuration for {iface}.",
                   "Issue `no shutdown`.",
                   "Confirm with `show ip interface brief` that both Status and Protocol "
                   "read up."],
    )


def _m_duplicate_ip(text: str, ctx: dict) -> dict | None:
    fails = [f for f in ctx.get("rule_findings", [])
             if f.get("check") == "duplicate_ip" and f.get("status") == "FAIL"]
    if not fails:
        return None
    return dict(
        root_cause="Two devices are answering for the same IPv4 address, so ARP caches "
                   "flip between them and reachability becomes intermittent.",
        evidence=fails[0].get("evidence", ""),
        next_command="show mac address-table address <conflicting MAC>",
        fix_steps=["Use the ARP/MAC evidence to locate the switch port behind the "
                   "unexpected MAC address.",
                   "Reassign that device to an unused address in the subnet.",
                   "Confirm only one MAC answers for the address afterwards."],
    )


def _m_gateway_mismatch(text: str, ctx: dict) -> dict | None:
    fails = [f for f in ctx.get("rule_findings", [])
             if f.get("check") == "gateway_mismatch" and f.get("status") == "FAIL"]
    if not fails:
        return None
    gw = re.search(r"Default Gateway\D*?(" + IPV4 + r")", text, re.I)
    return dict(
        root_cause="The host's configured default gateway does not match the router's "
                   "actual interface address for its VLAN, so off-subnet traffic is sent "
                   "to an address that never answers.",
        evidence=fails[0].get("evidence", ""),
        next_command="show ip interface brief (on the router, to read the real gateway address)",
        fix_steps=[
            "Correct the host's default gateway to the router's real address for this VLAN"
            + (f" (currently configured as {gw.group(1)})" if gw else "") + ".",
            "Re-test reachability to the gateway and then to an off-subnet host."],
    )


def _m_wrong_mask(text: str, ctx: dict) -> dict | None:
    fails = [f for f in ctx.get("rule_findings", [])
             if f.get("check") == "wrong_mask" and f.get("status") == "FAIL"]
    if not fails:
        return None
    return dict(
        root_cause="The host's subnet mask does not match the mask on its VLAN gateway, so "
                   "the host and the router disagree about which addresses are local.",
        evidence=fails[0].get("evidence", ""),
        next_command="show running-config interface <gateway subinterface>",
        fix_steps=["Correct the host's subnet mask to match the gateway's.",
                   "Leave the router interface alone unless the router is the side that "
                   "is actually wrong.",
                   "Re-test with a ping to the gateway."],
    )


def _m_dhcp_pool_mismatch(text: str, ctx: dict) -> dict | None:
    m = re.search(r"Network\s*:\s*(" + IPV4 + r")\s+mask\s+(" + IPV4 + r")", text, re.I)
    if not m:
        return None
    pool_net = m.group(1)
    expected = re.findall(IPV4, ctx.get("topology_note", "") + " " + ctx.get("symptom", ""))
    pool_prefix = ".".join(pool_net.split(".")[:3])
    for candidate in expected:
        if ".".join(candidate.split(".")[:3]) != pool_prefix:
            return dict(
                root_cause=f"The DHCP pool's network statement ({pool_net}) does not match "
                           f"the subnet the VLAN actually uses, so clients lease addresses "
                           f"from the wrong range and cannot reach their own gateway.",
                evidence=_line_containing(text, "Network", "mask"),
                next_command="show running-config | section ip dhcp pool",
                fix_steps=["Correct the pool's `network` statement to the VLAN's real subnet.",
                           "Set `default-router` to that subnet's gateway address.",
                           "Have an affected client release and renew, then check "
                           "`show ip dhcp binding`."],
            )
    return None


def _m_dhcp_exhausted(text: str, ctx: dict) -> dict | None:
    leased = re.search(r"Leased addresses\s*:\s*(\d+)", text, re.I)
    total = re.search(r"Total addresses\s*:\s*(\d+)", text, re.I)
    mask = re.search(r"mask\s+(255\.255\.255\.(?:1\d\d|2[0-5]\d|[89]\d))", text, re.I)
    if not leased:
        return None
    if total and int(leased.group(1)) < int(total.group(1)):
        return None
    if not total and not mask:
        return None
    return dict(
        root_cause="The DHCP pool has no free addresses left - it is sized smaller than the "
                   "number of hosts on the segment, so new clients get no lease.",
        evidence=(_line_containing(text, "Leased addresses") + " "
                  + _line_containing(text, "mask")).strip(),
        next_command="show ip dhcp conflict",
        fix_steps=["Widen the pool's network/mask to cover the whole VLAN subnet.",
                   "Keep the excluded-address ranges that protect static assignments.",
                   "Confirm new clients lease successfully."],
    )


def _m_dhcp_service_off(text: str, ctx: dict) -> dict | None:
    if not re.search(r"^\s*no service dhcp\s*$", text, re.M | re.I):
        return None
    return dict(
        root_cause="The DHCP service is globally disabled on the router (`no service dhcp`), "
                   "so no pool can hand out addresses regardless of how it is configured.",
        evidence=_line_containing(text, "no service dhcp"),
        next_command="show ip dhcp pool",
        fix_steps=["In global configuration mode, run `service dhcp`.",
                   "Confirm the pools reappear and clients can lease."],
    )


def _m_dhcp_helper(text: str, ctx: dict) -> dict | None:
    if "helper-address" in text.lower():
        return None
    if not re.search(r"interface\s+\S+\n(?:\s+.*\n)*", text, re.I):
        return None
    blob = (ctx.get("symptom", "") + " " + ctx.get("topology_note", "")).lower()
    if "dhcp" not in blob or "relay" not in blob and "helper" not in blob and "server" not in blob:
        return None
    if "show running-config interface" not in text.lower():
        return None
    return dict(
        root_cause="The VLAN's gateway subinterface has no `ip helper-address`, so DHCP "
                   "discover broadcasts from that VLAN are never relayed to the DHCP server "
                   "in another subnet.",
        evidence="The interface stanza in the supplied running-config contains no "
                 "`ip helper-address` line.",
        next_command="show ip dhcp server statistics",
        fix_steps=["On the VLAN subinterface: `ip helper-address <dhcp server IP>`.",
                   "Have a client on that VLAN renew its lease.",
                   "Confirm the binding appears in `show ip dhcp binding`."],
    )


def _m_dns_via_dhcp(text: str, ctx: dict) -> dict | None:
    m = re.search(r"dns-server\s+(" + IPV4 + r")", text, re.I)
    if not m:
        return None
    return dict(
        root_cause=f"The DHCP pool is handing out DNS server {m.group(1)}, which is not the "
                   f"resolver this network can actually reach, so name resolution fails for "
                   f"every client that leases from this pool.",
        evidence=_line_containing(text, "dns-server"),
        next_command="show running-config | section ip dhcp pool",
        fix_steps=["Correct the pool's `dns-server` to the internal DNS server's address.",
                   "Have affected clients renew their lease (no per-PC change is needed).",
                   "Re-test with nslookup for an internal hostname."],
    )


def _m_dns_static_stale(text: str, ctx: dict) -> dict | None:
    m = re.search(r"DNS Server\D*?(" + IPV4 + r")", text, re.I)
    if not m:
        return None
    if "dns-server" in text.lower():
        return None
    return dict(
        root_cause=f"The client is statically configured with DNS server {m.group(1)}, which "
                   f"no longer answers, so it cannot resolve any hostname while "
                   f"DHCP-configured hosts on the same VLAN are unaffected.",
        evidence=(_line_containing(text, "DNS Server") + " "
                  + _line_containing(text, "Request timed out")).strip(),
        next_command="show ip (on a working DHCP client, to read the current resolver)",
        fix_steps=["Update the client's static DNS server to the current resolver address.",
                   "Or switch the host to DHCP so future changes propagate automatically.",
                   "Re-test with nslookup."],
    )


def _m_dns_bad_record(text: str, ctx: dict) -> dict | None:
    if not re.search(r"show hosts|Address\(es\)", text, re.I):
        return None
    return dict(
        root_cause="The DNS zone holds an A record pointing at a stale address, so lookups "
                   "succeed but return the wrong host. This is a data problem in the zone, "
                   "not a resolver reachability problem.",
        evidence=_line_containing(text, "IN") or _line_containing(text, "Address(es)"),
        next_command="show hosts (on the DNS server)",
        fix_steps=["Correct the A record to the live server's address.",
                   "Flush the client resolver cache.",
                   "Re-test with nslookup and confirm the returned address."],
    )


def _m_missing_route(text: str, ctx: dict) -> dict | None:
    fails = [f for f in ctx.get("rule_findings", [])
             if f.get("check") == "missing_route" and f.get("status") == "FAIL"]
    if not fails:
        return None
    if re.search(r"area\s+\d", text, re.I) or re.search(r"passive-interface", text, re.I):
        return None
    m = re.search(r"no route to (\S+?)\.?(?:\s|$)", fails[0].get("message", ""))
    net = m.group(1).rstrip(".") if m else "the remote network"
    return dict(
        root_cause=f"The router has no route to {net}, so traffic for it is dropped. The "
                   f"WAN link itself is up, which points at a missing routing entry rather "
                   f"than a link failure.",
        evidence=fails[0].get("evidence", ""),
        next_command=f"show ip route {net.split('/')[0]}",
        fix_steps=[f"Add a static route toward the remote network, e.g. "
                   f"`ip route {net.replace('/', ' ')} <next-hop>`, or advertise it in the IGP.",
                   "Verify the entry appears in `show ip route`.",
                   "Test end-to-end reachability from a LAN host."],
    )


def _m_ospf_area_mismatch(text: str, ctx: dict) -> dict | None:
    areas = re.findall(r"network\s+" + IPV4 + r"\s+[\d.]+\s+area\s+(\d+)", text, re.I)
    if len(set(areas)) < 2:
        return None
    return dict(
        root_cause="The two routers advertise the shared link in different OSPF areas, so "
                   "no adjacency forms and no routes are exchanged across it.",
        evidence="; ".join(l.strip() for l in text.splitlines()
                           if re.search(r"area\s+\d", l, re.I))[:400],
        next_command="show ip ospf interface <wan interface>",
        fix_steps=["Pick the correct area for the link (usually area 0 for a backbone link).",
                   "On the mismatched router: `router ospf 1` -> remove the wrong network "
                   "statement and re-add it with the correct area.",
                   "Confirm the neighbour reaches FULL in `show ip ospf neighbor`."],
    )


def _m_passive_interface(text: str, ctx: dict) -> dict | None:
    m = re.search(r"passive-interface\s+(\S+)", text, re.I)
    if not m:
        return None
    iface = m.group(1)
    if not re.match(r"(?i)(serial|s\d)", iface):
        return None
    return dict(
        root_cause=f"{iface} is configured as an OSPF passive interface. Passive interfaces "
                   f"do not send hellos, so the adjacency over that link never forms and its "
                   f"routes are never exchanged.",
        evidence=_line_containing(text, "passive-interface"),
        next_command="show ip ospf interface brief",
        fix_steps=[f"On the router: `router ospf 1` -> `no passive-interface {iface}`.",
                   "Make the LAN-facing interface passive instead, if that was the intent.",
                   "Confirm the neighbour reaches FULL and the routes appear."],
    )


def _m_static_route_bad_nexthop(text: str, ctx: dict) -> dict | None:
    m = re.search(r"^S\s+(\S+)\s+\[[\d/]+\]\s+via\s+(" + IPV4 + r")", text, re.M)
    if not m:
        return None
    if not re.search(r"ping\s+" + re.escape(m.group(2)), text, re.I):
        return None
    if "timed out" not in text.lower():
        return None
    return dict(
        root_cause=f"The static route for {m.group(1)} points at next hop {m.group(2)}, which "
                   f"is not reachable. The route is installed but black-holes traffic because "
                   f"the next hop never resolves.",
        evidence=(_line_containing(text, "via " + m.group(2)) + " | "
                  + _line_containing(text, "ping " + m.group(2))).strip(),
        next_command=f"show ip route {m.group(2)}",
        fix_steps=[f"Remove the bad route: `no ip route {m.group(1).replace('/', ' ')} "
                   f"{m.group(2)}`.",
                   "Re-add it pointing at the correct next-hop address on the WAN link.",
                   "Verify with `show ip route static` and an end-to-end ping."],
    )


def _m_acl_not_applied(text: str, ctx: dict) -> dict | None:
    if not re.search(r"(Inbound|Outgoing)\s+access list is not set", text, re.I):
        return None
    m = re.search(r"access list (\d+)", text, re.I)
    acl = m.group(1) if m else "the ACL"
    return dict(
        root_cause=f"ACL {acl} exists with the correct rules but has never been applied to "
                   f"the interface, so no filtering happens at all.",
        evidence=_line_containing(text, "access list is not set"),
        next_command=f"show access-lists {acl}",
        fix_steps=[f"On the interface: `ip access-group {acl} in` (or `out`, matching intent).",
                   "Re-test that the traffic the ACL is meant to block is now blocked.",
                   "Confirm with `show ip interface <interface>`."],
    )


def _m_acl_wrong_direction(text: str, ctx: dict) -> dict | None:
    m = re.search(r"Outgoing\s+access list is (\d+)", text, re.I)
    if not m:
        return None
    blob = (ctx.get("symptom", "") + ctx.get("topology_note", "")).lower()
    if "inbound" not in blob and "incoming" not in blob and "direction" not in blob:
        return None
    return dict(
        root_cause=f"ACL {m.group(1)} is applied in the outbound direction when the traffic it "
                   f"is meant to control arrives inbound on that interface, so it never "
                   f"matches the intended packets.",
        evidence=_line_containing(text, "access list is"),
        next_command=f"show ip interface <interface>",
        fix_steps=[f"Remove the wrong binding: `no ip access-group {m.group(1)} out`.",
                   f"Apply it inbound: `ip access-group {m.group(1)} in`.",
                   "Re-test and confirm with `show ip interface <interface>`."],
    )


def _m_acl_missing_permit(text: str, ctx: dict) -> dict | None:
    if not re.search(r"access list \d+", text, re.I) and "access-list" not in text.lower():
        return None
    if not re.search(r"deny", text, re.I) and "permit" not in text.lower():
        return None
    blob = (ctx.get("symptom", "") + " " + ctx.get("topology_note", "")).lower()
    if not any(w in blob for w in ("blocked", "denied", "cannot reach", "fails", "refused",
                                   "time out", "timed out", "no access")):
        return None
    return dict(
        root_cause="The ACL has no entry permitting the traffic the user needs, so it falls "
                   "through to the implicit `deny ip any any` at the end of the list.",
        evidence="; ".join(l.strip() for l in text.splitlines()
                           if re.search(r"\b(permit|deny)\b", l, re.I))[:400],
        next_command="show ip interface <interface> (confirm where and in which direction "
                     "the ACL is applied)",
        fix_steps=["Add a permit entry for the required traffic ahead of the implicit deny.",
                   "Keep it as specific as possible (protocol, source, destination, port).",
                   "Confirm the new entry's match counter increments in `show access-lists`."],
    )


def _m_nat_no_inside_outside(text: str, ctx: dict) -> dict | None:
    if "ip nat" not in text.lower():
        return None
    has_inside = re.search(r"ip nat inside\s*$", text, re.M | re.I)
    has_outside = re.search(r"ip nat outside\s*$", text, re.M | re.I)
    if has_inside and has_outside:
        return None
    if not re.search(r"ip nat inside source", text, re.I):
        return None
    # Absence of the designations is only meaningful if the command that
    # produced this capture would have shown them. `show running-config |
    # include ip nat inside source static` filters them out, so concluding
    # "missing" from that output would be a guess. Defer to the deterministic
    # checker, which reports the same situation as SKIPPED.
    from app.rules.protocol_checks import _designation_would_be_visible
    visible, _why = _designation_would_be_visible(text)
    if not visible:
        return None
    missing = "outside" if has_inside else "inside" if has_outside else "inside and outside"
    return dict(
        root_cause=f"NAT is configured with a translation rule but the interfaces are not "
                   f"marked - the `ip nat {missing}` designation is missing - so the router "
                   f"never applies the translation.",
        evidence="; ".join(l.strip() for l in text.splitlines()
                           if "nat" in l.lower())[:400],
        next_command="show ip nat statistics",
        fix_steps=["On the LAN interface: `ip nat inside`.",
                   "On the WAN interface: `ip nat outside`.",
                   "Re-test outbound access and check `show ip nat translations`."],
    )


def _m_nat_wrong_interface(text: str, ctx: dict) -> dict | None:
    m = re.search(r"ip nat inside source list \S+ interface (\S+) overload", text, re.I)
    if not m:
        return None
    iface = m.group(1)
    for line in text.splitlines():
        if iface.lower().replace("serial", "s") in line.lower().replace("serial", "s") \
                and re.search(r"administratively down|down\s+down", line, re.I):
            return dict(
                root_cause=f"The NAT overload statement points at the wrong outside "
                           f"interface: {iface}, which is administratively down and has no "
                           f"address, instead of the live WAN link. No usable global address "
                           f"is available, so translations never form.",
                evidence=line.strip(),
                next_command="show ip interface brief",
                fix_steps=[f"Re-point the rule at the live outside interface: "
                           f"`ip nat inside source list <acl> interface <live-wan> overload`.",
                           f"Remove the stale statement referencing {iface}.",
                           "Re-test and confirm entries in `show ip nat translations`."],
            )
    return None


def _m_wireless_psk(text: str, ctx: dict) -> dict | None:
    if not re.search(r"wpa-psk|AUTH_FAILED|passphrase|pre-shared", text, re.I):
        return None
    return dict(
        root_cause="The client's saved WPA2 pre-shared key does not match the key configured "
                   "on the access point, so the 4-way handshake fails and the client never "
                   "associates.",
        evidence=(_line_containing(text, "wpa-psk") + " | "
                  + _line_containing(text, "AUTH")).strip(" |"),
        next_command="show dot11 associations",
        fix_steps=["Update the client's saved Wi-Fi profile with the AP's current passphrase.",
                   "Do not change the AP - its configuration is the reference.",
                   "Confirm the client appears in `show dot11 associations`."],
    )


def _m_wireless_ssid_vlan(text: str, ctx: dict) -> dict | None:
    pairs = re.findall(r"ssid\s+(\S+)\s*\n\s*vlan\s+(\d+)", text, re.I)
    if len(pairs) < 2:
        return None
    vlans = {v for _, v in pairs}
    if len(vlans) > 1:
        return None
    return dict(
        root_cause=f"Two different SSIDs are bound to the same VLAN ({pairs[0][1]}), so "
                   f"clients on the SSID that should reach the other VLAN land in the wrong "
                   f"subnet and get the wrong addressing and access.",
        evidence="; ".join(f"ssid {s} -> vlan {v}" for s, v in pairs),
        next_command="show running-config interface Dot11Radio0",
        fix_steps=["Re-bind the mis-mapped SSID to its intended VLAN under the radio "
                   "interface.",
                   "Reconnect a client and confirm it receives an address in the right "
                   "subnet."],
    )


def _m_wireless_ssid_typo(text: str, ctx: dict) -> dict | None:
    m = re.search(r"saved profile SSID:\s*\"?([^\"\n]+)\"?", text, re.I)
    if not m:
        return None
    configured = re.findall(r"^\s*ssid\s+(\S+)\s*$", text, re.M | re.I)
    client = m.group(1).strip()
    for real in configured:
        if real != client and real.lower().replace("-", "").replace("_", "") == \
                client.lower().replace("-", "").replace("_", ""):
            return dict(
                root_cause=f"The client's manually entered SSID \"{client}\" does not exactly "
                           f"match the AP's configured SSID \"{real}\" (case and separator "
                           f"differ). SSIDs are case-sensitive, and a non-broadcast network "
                           f"cannot be found by an approximate name.",
                evidence=f"AP configured SSID: {real}; client saved profile: {client}",
                next_command="show dot11 associations",
                fix_steps=[f"Correct the client's saved SSID to exactly \"{real}\".",
                           "Leave the SSID hidden if that is the intended design.",
                           "Confirm association in `show dot11 associations`."],
            )
    return None


SIGNATURES = [
    Signature("vlan_inactive", "Layer 2", "high", _m_vlan_inactive),
    Signature("native_vlan_mismatch", "Layer 2", "high", _m_native_vlan),
    Signature("trunk_allowed_vlan", "Layer 2", "high", _m_trunk_allowed),
    Signature("wireless_ssid_typo", "Layer 1/2", "medium", _m_wireless_ssid_typo),
    Signature("wireless_ssid_vlan", "Layer 2", "high", _m_wireless_ssid_vlan),
    Signature("wireless_psk", "Layer 1/2", "high", _m_wireless_psk),
    Signature("interface_admin_down", "Layer 3", "high", _m_admin_down),
    Signature("duplicate_ip", "Layer 3", "high", _m_duplicate_ip),
    Signature("dhcp_pool_mismatch", "Layer 7", "high", _m_dhcp_pool_mismatch),
    Signature("dhcp_exhausted", "Layer 7", "high", _m_dhcp_exhausted),
    Signature("dhcp_service_off", "Layer 7", "high", _m_dhcp_service_off),
    Signature("dns_via_dhcp", "Layer 7", "medium", _m_dns_via_dhcp),
    Signature("dns_bad_record", "Layer 7", "medium", _m_dns_bad_record),
    Signature("dns_static_stale", "Layer 7", "medium", _m_dns_static_stale),
    Signature("ospf_area_mismatch", "Layer 3", "high", _m_ospf_area_mismatch),
    Signature("ospf_passive_interface", "Layer 3", "medium", _m_passive_interface),
    Signature("static_route_bad_nexthop", "Layer 3", "medium", _m_static_route_bad_nexthop),
    Signature("missing_route", "Layer 3", "high", _m_missing_route),
    Signature("acl_not_applied", "Layer 3/4", "high", _m_acl_not_applied),
    Signature("acl_wrong_direction", "Layer 3/4", "medium", _m_acl_wrong_direction),
    # nat_wrong_interface is checked first: a rule pointing at a dead interface
    # is a more specific finding than "the designations are missing", and the
    # two can look alike in a filtered capture.
    Signature("nat_wrong_interface", "Layer 3", "medium", _m_nat_wrong_interface),
    Signature("nat_no_inside_outside", "Layer 3", "high", _m_nat_no_inside_outside),
    Signature("dhcp_helper_missing", "Layer 3", "medium", _m_dhcp_helper),
    Signature("gateway_mismatch", "Layer 3", "high", _m_gateway_mismatch),
    Signature("wrong_mask", "Layer 3", "medium", _m_wrong_mask),
    Signature("access_wrong_vlan", "Layer 2", "medium", _m_access_wrong_vlan),
    Signature("acl_missing_permit", "Layer 3/4", "medium", _m_acl_missing_permit),
]


def diagnose_offline(context: dict[str, Any]) -> str:
    """Produce a diagnosis JSON string from the case context.

    `context` carries only what a language model would also receive:
    case_id, symptom, topology_note, show_output, rule_findings.
    """
    case_id = context.get("case_id", "UNKNOWN")
    show_output = context.get("show_output", "") or ""

    for sig in SIGNATURES:
        hit = sig.apply(show_output, context)
        if hit:
            result = {
                "case_id": case_id,
                "root_cause": hit["root_cause"],
                "osi_layer": hit["osi_layer"],
                "confidence": hit["confidence"],
                "evidence": (hit.get("evidence") or "").strip()
                            or "(matched pattern in the supplied output)",
                "next_command": hit["next_command"],
                "fix_steps": hit["fix_steps"],
                "_mock_signature": hit["signature"],
            }
            return json.dumps(result, indent=2)

    return json.dumps({
        "case_id": case_id,
        "root_cause": "Insufficient evidence to identify a specific root cause from the "
                      "supplied output. No known fault signature matched.",
        "osi_layer": "Layer 3",
        "confidence": "low",
        "evidence": "The supplied show output does not contain a line this engine can tie "
                    "to a specific fault. Reported honestly rather than guessing.",
        "next_command": "show running-config (on the device named in the topology note)",
        "fix_steps": [
            "Do not apply any change yet - collect more evidence first.",
            "Capture the running configuration of the device the symptom points at.",
            "Capture `show ip interface brief` and the protocol-specific show command for "
            "this fault category.",
            "Re-run the diagnosis once the additional evidence is attached.",
        ],
        "_mock_signature": "no_match",
    }, indent=2)
