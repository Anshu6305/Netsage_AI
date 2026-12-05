# C003 — Access port assigned wrong VLAN

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | VLAN |
| Severity | Medium |
| Difficulty | easy |
| OSI layer | Layer 2 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

PC-B should be in VLAN 20 (Marketing, 192.168.20.0/24) but is patched into SW1 Fa0/8.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Access port assigned wrong VLAN** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-B receives an IP address via DHCP but it is on the 192.168.10.0/24 (VLAN 10) range instead of 192.168.20.0/24, and cannot reach Marketing file share.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Fa0/8 is statically assigned to VLAN 10 instead of VLAN 20. Fix: `switchport access vlan 20` on Fa0/8.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On SW1: `interface fa0/8` -> `switchport access vlan 20`. Then release/renew PC-B's DHCP lease so it picks up a VLAN 20 address.

## 8. Verification

```
show interfaces fa0/8 switchport
```

'Access Mode VLAN: 20 (MARKETING)' and PC-B's next lease comes from 192.168.20.0/24.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C003
```
…or pick it on the **Diagnose** page of the app.
