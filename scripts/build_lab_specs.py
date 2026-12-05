#!/usr/bin/env python3
"""
Generate a reproducible lab specification for every case.

    python3 scripts/build_lab_specs.py

Writes `data/reproducible_labs/<case_id>/` containing:

    README.md            the eight-section specification
    topology.md          devices, interfaces, addressing
    fault_injection.md   exactly what to break, and how
    show_commands.txt    the commands that collect the evidence
    evidence.txt         the capture this case diagnoses
    expected_result.md   expected diagnosis, fix and verification

WHAT THESE ARE, HONESTLY
------------------------
Everything in a generated spec is derived from fields the case already
declares - topology_note, concept_tag, show_output, expected_fault,
expected_fix, verification_command, expected_verification. Nothing is
invented here, and nothing claims to be a capture.

Each spec is stamped with the case's provenance tier and says plainly what a
reviewer can expect:

  verified_packet_tracer     rebuild it and you will see this exact output;
                             screenshots of the original session are included
  reproducible_lab_scenario  Packet Tracer supports this topology and this
                             fault, so you can rebuild it and confirm the
                             evidence yourself - but the supplied text was
                             authored, not captured
  synthetic_evaluation       NOT faithfully reproducible in Packet Tracer; the
                             spec explains why, and the case is for pipeline
                             evaluation only

The initial-configuration section is reconstructed from the topology note and
the expected fix. It is marked as reconstructed, because it is: no case except
PT-DHCP-001 has a captured configuration to quote.
"""
from __future__ import annotations

import json
import re
import shutil

import _bootstrap  # noqa: F401
from app import config

OUT = config.DATA_DIR / "reproducible_labs"

TIER_BLURB = {
    "verified_packet_tracer": (
        "**Provenance: `verified_packet_tracer`.** This case was built and broken in a real "
        "Cisco Packet Tracer session. Screenshots of that session are included with the "
        "case. Rebuild it from the steps below and you will see the same output."),
    "reproducible_lab_scenario": (
        "**Provenance: `reproducible_lab_scenario`.** The command output for this case was "
        "authored, not captured. The topology, the initial configuration and the injected "
        "fault are all things Packet Tracer genuinely supports, so you can rebuild this "
        "lab and confirm the evidence for yourself. Until you do, treat the output below "
        "as a faithful reconstruction rather than a capture."),
    "synthetic_evaluation": (
        "**Provenance: `synthetic_evaluation`. NOT reproducible in Packet Tracer.** The "
        "fault is technically real and the case is coherent, but Packet Tracer cannot "
        "produce this evidence. The reason is given under *Reproducibility* below. Use "
        "this case to evaluate the pipeline, not to demonstrate a lab."),
}


IFACE = (r"(?:GigabitEthernet|FastEthernet|Dot11Radio|Serial|Gi|Fa|Se)"
         r"\d+(?:/\d+)*(?:\.\d+)?")
IPV4 = r"(?:\d{1,3}\.){3}\d{1,3}"


def _mask(prefix: str) -> str:
    import ipaddress
    return str(ipaddress.IPv4Network(f"0.0.0.0/{prefix}").netmask)


def reconstruct_config(case: dict) -> str:
    """Derive the intended pre-fault configuration from what the case declares.

    This is a RECONSTRUCTION, and every generated file says so. It is built
    only from devices, interfaces, addresses and VLANs that the case's own
    topology note names - nothing is invented. Where the note is thin the
    output is thin, which is the honest outcome; the reviewer is told to build
    the topology as described and make it work before injecting the fault.
    """
    topo = case.get("topology_note", "")
    devices: dict[str, list[str]] = {}
    hosts: list[str] = []
    vlans: set[str] = set()

    def dev(name: str) -> list[str]:
        return devices.setdefault(name, [])

    # 1. router / switch interfaces carrying an address. Handles all of:
    #      "R1 Gi0/0.10 is 192.168.10.1/24"
    #      "Gi0/0.10 (VLAN10) = 192.168.10.1"
    #      "R1 Fa0/0: 192.168.10.1 255.255.255.0"
    last_device = None
    for m in re.finditer(
            r"\b(?:(?P<dev>[A-Z][\w\-]*\d*)\s+)?(?P<if>" + IFACE + r")\s*"
            r"(?:\(\s*VLAN\s*\d+\s*\)\s*)?(?:is|=|:)?\s*"
            r"(?P<ip>" + IPV4 + r")(?:/(?P<pfx>\d{1,2}))?", topo):
        device = m.group("dev")
        if device and re.match(r"^(?:Gi|Fa|Se|Serial|Gigabit|Fast|Dot11)", device, re.I):
            device = None
        if device:
            last_device = device
        device = device or last_device or "R1"
        iface, ip, prefix = m.group("if"), m.group("ip"), m.group("pfx") or "24"
        block = dev(device)
        block.append(f"interface {iface}")
        vlan = re.search(r"\.(\d+)$", iface)
        if vlan:
            block.append(f" encapsulation dot1Q {vlan.group(1)}")
            vlans.add(vlan.group(1))
        block.append(f" ip address {ip} {_mask(prefix)}")
        block.append(" no shutdown")
        block.append("!")

    # 2. access ports:  "SW1 Fa0/5 (access, VLAN 20)"
    for m in re.finditer(
            r"\b([A-Z][\w\-]*)\s+(" + IFACE + r")\s*\(\s*access[,\s]+VLAN\s*(\d+)",
            topo, re.I):
        device, iface, vid = m.groups()
        vlans.add(vid)
        block = dev(device)
        block.append(f"interface {iface}")
        block.append(" switchport mode access")
        block.append(f" switchport access vlan {vid}")
        block.append("!")

    # 3. trunk ports:  "trunk Gi0/1" / "trunks to SW2 via Gi0/1"
    for m in re.finditer(r"trunk[s]?\b[^.]{0,40}?\b(" + IFACE + r")", topo, re.I):
        iface = m.group(1)
        # A subinterface that already carries an IP address is a routed
        # subinterface, not a trunk port. Do not re-declare it as a trunk.
        already_addressed = any(f"interface {iface}" in b and
                                any(l.strip().startswith("ip address") for l in b)
                                for b in devices.values())
        if already_addressed or "." in iface:
            continue
        pre = topo[:m.start()]
        names = re.findall(r"\b(SW\d+|R\d+)\b", pre)
        owner = names[-1] if names else None
        block = dev(owner or "SW1")
        if f"interface {iface}" not in block:
            block.append(f"interface {iface}")
            block.append(" switchport mode trunk")
            block.append(" switchport trunk encapsulation dot1q")
            block.append("!")

    # 4. hosts:  "PC-A (VLAN 20, 192.168.20.10/24)" and gateways named for them
    for m in re.finditer(
            r"\b(PC[\w\-]*|Laptop[\w\-]*|SRV[\w\-]*|Server[\w\-]*)\s*"
            r"\(?\s*(?:VLAN\s*(\d+)\s*,\s*)?(" + IPV4 + r")(?:/(\d{1,2}))?", topo):
        name, vid, ip, prefix = m.group(1), m.group(2), m.group(3), m.group(4) or "24"
        if vid:
            vlans.add(vid)
        gw = re.search(r"gateway\s+(" + IPV4 + r")", topo, re.I)
        hosts.append(
            f"{name}: IP {ip} / mask {_mask(prefix)}"
            + (f" / VLAN {vid}" if vid else "")
            + (f" / gateway {gw.group(1)}" if gw else ""))

    # 5. any other VLAN ids mentioned
    for m in re.finditer(r"VLAN\s*(\d+)", topo, re.I):
        vlans.add(m.group(1))

    out: list[str] = []
    if vlans:
        switch = next((d for d in devices if d.upper().startswith("SW")), "SW1")
        out.append(f"! --- {switch}: VLAN database ---")
        out.append("enable")
        out.append("configure terminal")
        for vid in sorted(vlans, key=int):
            out.append(f"vlan {vid}")
        out.append("end")
        out.append("")

    for device, block in devices.items():
        out.append(f"! --- {device} ---")
        out.append("enable")
        out.append("configure terminal")
        out.extend(dict.fromkeys(block))
        out.append("end")
        out.append("")

    if hosts:
        out.append("! --- End hosts (configure in the device's IP settings) ---")
        for h in dict.fromkeys(hosts):
            out.append(f"! {h}")

    if not out:
        networks = sorted(set(re.findall(IPV4 + r"/\d{1,2}", topo)))
        lines = ["! No interface-level configuration could be derived automatically from",
                 "! this case's topology note. Build the topology exactly as topology.md",
                 "! describes it, confirm end-to-end connectivity works, and only then",
                 "! inject the fault."]
        if networks:
            lines.append("!")
            lines.append("! Networks named in the topology note:")
            lines += [f"!   {n}" for n in networks]
        return "\n".join(lines)
    return "\n".join(out).strip()


def build_one(case: dict) -> None:
    cid = case["case_id"]
    folder = OUT / cid
    folder.mkdir(parents=True, exist_ok=True)
    tier = case.get("provenance", "synthetic_evaluation")
    note = case.get("reproduction_note", "")

    (folder / "topology.md").write_text(
        f"# Topology — {cid}\n\n"
        f"**Category:** {case['category']} · **Severity:** {case['severity']} · "
        f"**Difficulty:** {case.get('difficulty','-')} · "
        f"**OSI layer:** {case['osi_layer']}\n\n"
        f"## Description\n\n{case['topology_note']}\n\n"
        f"## Reconstructed initial configuration\n\n"
        f"> Reconstructed from the topology note above, not captured from a device.\n"
        f"> Adjust interface numbering to match the hardware you build it on, and add\n"
        f"> anything the note leaves implicit before you inject the fault.\n\n"
        f"```\n{reconstruct_config(case)}\n```\n",
        encoding="utf-8")

    (folder / "fault_injection.md").write_text(
        f"# Fault injection — {cid}\n\n"
        f"**Fault:** {case['concept_tag']}\n\n"
        f"Introduce exactly one fault into the working topology, then confirm the symptom "
        f"below appears. Change nothing else — a lab with two faults teaches nothing "
        f"about either.\n\n"
        f"## Expected symptom once the fault is in place\n\n{case['symptom']}\n\n"
        f"## What the fault actually is\n\n{case['expected_fault']}\n\n"
        f"## Reversing it\n\nApply the fix in `expected_result.md` to return the lab to "
        f"its working state.\n",
        encoding="utf-8")

    commands = [line.split("#", 1)[1].split(">", 1)[-1].strip() if "#" in line else line
                for line in case["show_output"].splitlines()
                if re.match(r"^\s*\S+\s*[#>]\s*\S", line)]
    cmds = "\n".join(dict.fromkeys(
        re.sub(r"^\S+\s*[#>]\s*", "", line).strip()
        for line in case["show_output"].splitlines()
        if re.match(r"^\s*\S+\s*[#>]\s*\S", line)))
    (folder / "show_commands.txt").write_text(
        f"# Evidence-collection commands for {cid}\n"
        f"# Run these on the devices named in topology.md once the fault is in place.\n\n"
        f"{cmds}\n\n"
        f"# Next command NetSage recommends after the diagnosis:\n"
        f"{case['next_command']}\n\n"
        f"# Verification command, after the fix:\n"
        f"{case['verification_command']}\n",
        encoding="utf-8")

    (folder / "evidence.txt").write_text(
        f"! Evidence for {cid} — provenance: {tier}\n"
        f"! {'Captured from a real Packet Tracer session.' if tier == 'verified_packet_tracer' else 'Authored for this project; not captured from a device.'}\n!\n"
        + case["show_output"] + "\n",
        encoding="utf-8")

    (folder / "expected_result.md").write_text(
        f"# Expected result — {cid}\n\n"
        f"## Expected diagnosis\n\n{case['expected_fault']}\n\n"
        f"- **OSI layer:** {case['osi_layer']}\n"
        f"- **Severity:** {case['severity']}\n"
        f"- **Concept:** {case['concept_tag']}\n\n"
        f"## Next diagnostic command\n\n```\n{case['next_command']}\n```\n\n"
        f"## Recommended fix\n\n"
        f"> A recommendation. NetSage AI never applies configuration; a human runs this.\n\n"
        f"{case['expected_fix']}\n\n"
        f"## Verification\n\n```\n{case['verification_command']}\n```\n\n"
        f"**A successful fix looks like:** {case['expected_verification']}\n",
        encoding="utf-8")

    real_note = ""
    if case.get("lab_folder"):
        real_note = (f"\n## Original session material\n\n"
                     f"Screenshots, the original lab instructions and the transcribed "
                     f"captures live in [`{case['lab_folder']}`](../../../{case['lab_folder']}).\n")

    (folder / "README.md").write_text(
        f"# {cid} — {case['concept_tag']}\n\n"
        f"{TIER_BLURB.get(tier, '')}\n\n"
        f"| | |\n| --- | --- |\n"
        f"| Category | {case['category']} |\n"
        f"| Severity | {case['severity']} |\n"
        f"| Difficulty | {case.get('difficulty','-')} |\n"
        f"| OSI layer | {case['osi_layer']} |\n"
        f"| Provenance | `{tier}` |\n\n"
        f"## 1. Topology\n\n{case['topology_note']}\n\n"
        f"Full detail and the reconstructed configuration: [`topology.md`](topology.md).\n\n"
        f"## 2. Initial configuration\n\n"
        f"See [`topology.md`](topology.md). Build it, and confirm the network works "
        f"before introducing the fault.\n\n"
        f"## 3. Fault to introduce\n\n**{case['concept_tag']}** — see "
        f"[`fault_injection.md`](fault_injection.md).\n\n"
        f"## 4. Expected symptom\n\n{case['symptom']}\n\n"
        f"## 5. Commands to collect evidence\n\n"
        f"See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses "
        f"is [`evidence.txt`](evidence.txt).\n\n"
        f"## 6. Expected diagnosis\n\n{case['expected_fault']}\n\n"
        f"## 7. Fix\n\n> Recommendation only — NetSage AI never applies configuration.\n\n"
        f"{case['expected_fix']}\n\n"
        f"## 8. Verification\n\n```\n{case['verification_command']}\n```\n\n"
        f"{case['expected_verification']}\n\n"
        f"## Reproducibility\n\n{note}\n"
        f"{real_note}"
        f"\n## Run this case in NetSage AI\n\n```bash\n"
        f"python3 scripts/run_diagnosis.py --cases {cid}\n```\n"
        f"…or pick it on the **Diagnose** page of the app.\n",
        encoding="utf-8")


def main() -> int:
    cases = json.loads(config.CASES_JSON.read_text(encoding="utf-8"))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    by_tier: dict[str, list[str]] = {}
    for case in cases:
        build_one(case)
        by_tier.setdefault(case.get("provenance", "?"), []).append(case["case_id"])

    index = ["# Reproducible lab specifications", "",
             "One folder per case, each in the same eight-section format: topology, "
             "initial configuration, fault injection, expected symptom, evidence "
             "commands, expected diagnosis, fix, verification.", "",
             "**These are generated.** Rebuild them with "
             "`python3 scripts/build_lab_specs.py` after changing the dataset — do not "
             "edit them by hand.", "",
             "## What the provenance tiers mean here", "",
             "| Tier | Can a reviewer reproduce it? |", "| --- | --- |",
             "| `verified_packet_tracer` | Yes — and screenshots of the original session "
             "are included |",
             "| `reproducible_lab_scenario` | Yes — Packet Tracer supports the topology and "
             "the fault, though the supplied text was authored |",
             "| `synthetic_evaluation` | No — the spec says why |", "",
             "## Index", ""]
    for tier in ("verified_packet_tracer", "reproducible_lab_scenario",
                 "synthetic_evaluation"):
        ids = by_tier.get(tier, [])
        if not ids:
            continue
        index.append(f"### `{tier}` — {len(ids)} case(s)")
        index.append("")
        for cid in ids:
            case = next(c for c in cases if c["case_id"] == cid)
            index.append(f"- [`{cid}`]({cid}/README.md) — {case['category']} · "
                         f"{case['concept_tag']}")
        index.append("")
    (OUT / "README.md").write_text("\n".join(index), encoding="utf-8")

    print(f"Wrote {len(cases)} lab specifications -> {OUT}")
    for tier, ids in sorted(by_tier.items()):
        print(f"  {tier:26s} {len(ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
