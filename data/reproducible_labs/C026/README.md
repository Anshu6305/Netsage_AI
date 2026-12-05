# C026 — NAT ACL wildcard mask typo

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | NAT |
| Severity | Medium |
| Difficulty | hard |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 performs NAT overload for the inside VLANs. ACL 1 selects which inside networks are translated: VLAN 10 (192.168.10.0/24) and VLAN 30 (192.168.30.0/24), each needing wildcard 0.0.0.255.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**NAT ACL wildcard mask typo** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Hosts in VLAN 10 (192.168.10.0/24) reach the internet fine; hosts in VLAN 30 (192.168.30.0/24) cannot reach anything outside, and no translations appear for them.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Entry 20 of ACL 1 carries wildcard 0.0.0.0 instead of 0.0.0.255. A 0.0.0.0 wildcard is an exact-host match, so it matches only the network address 192.168.30.0 itself and no real host in VLAN 30. Their traffic is never selected for translation, which is why the entry shows 0 matches and no VLAN 30 entries appear in the translation table. Fix: `no 20` then `20 permit 192.168.30.0 0.0.0.255` under `ip access-list standard 1`.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Correct the wildcard on entry 20 so it covers the whole VLAN 30 subnet: `ip access-list standard 1` -> `no 20` -> `20 permit 192.168.30.0 0.0.0.255`.

## 8. Verification

```
show access-lists 1  then  show ip nat translations
```

Entry 20 reads wildcard 0.0.0.255 and its match counter rises; VLAN 30 hosts appear in the translation table alongside VLAN 10.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C026
```
…or pick it on the **Diagnose** page of the app.
