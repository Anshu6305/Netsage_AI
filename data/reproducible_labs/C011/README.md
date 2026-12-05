# C011 — Missing ip helper-address for relayed DHCP

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DHCP |
| Severity | High |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

DHCP server sits in VLAN 99 (192.168.99.10); clients in VLAN 40 must have requests relayed by R1 Gi0/0.40.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Missing ip helper-address for relayed DHCP** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

All VLAN 40 clients fail to obtain a DHCP lease while VLAN 99 (local to server) works fine.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Gi0/0.40 has no `ip helper-address 192.168.99.10`, so broadcast DHCP DISCOVER packets from VLAN 40 are never relayed to the DHCP server. Fix: add `ip helper-address 192.168.99.10` to Gi0/0.40.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `interface gigabitethernet0/0.40` -> `ip helper-address 192.168.99.10`.

## 8. Verification

```
show ip dhcp binding
```

A VLAN 40 client appears in the binding table with a 192.168.40.0/24 address after a DHCP renew.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C011
```
…or pick it on the **Diagnose** page of the app.
