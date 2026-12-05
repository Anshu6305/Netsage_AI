# C002 — VLAN not allowed on trunk

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | VLAN |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 2 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

SW1 (VLAN 30 hosts) trunks to SW2 via Gi0/1. SW2 hosts VLAN 30 server 192.168.30.5.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**VLAN not allowed on trunk** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Hosts in VLAN 30 on SW1 cannot reach the VLAN 30 server on SW2; VLAN 30 hosts on SW1 can reach each other locally.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

VLAN 30 is missing from the trunk's allowed-VLAN list on Gi0/1, so VLAN 30 traffic is pruned at the trunk. Fix: `switchport trunk allowed vlan add 30` on the Gi0/1 trunk port(s).

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On SW1 Gi0/1 (and the matching port on SW2): `switchport trunk allowed vlan add 30`.

## 8. Verification

```
show interfaces trunk
```

Gi0/1's 'Vlans allowed on trunk' list reads 1,10,20,30 and VLAN 30 also appears under 'Vlans allowed and active in management domain'.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C002
```
…or pick it on the **Diagnose** page of the app.
