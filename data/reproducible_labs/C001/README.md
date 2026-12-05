# C001 — VLAN not created on switch

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | VLAN |
| Severity | High |
| Difficulty | easy |
| OSI layer | Layer 2 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

PC-A (VLAN 20, 192.168.20.10/24) connects to SW1 Fa0/5 (access, VLAN 20). SW1 uplinks to SW2/R1 via trunk Gi0/1.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**VLAN not created on switch** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-A has no connectivity to anything, including other VLAN 20 hosts on the same switch.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

VLAN 20 does not exist in the switch's VLAN database, so Fa0/5 (assigned to VLAN 20) is operationally inactive. Fix: create VLAN 20 with `vlan 20` / `name <name>` in config mode.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On SW1: `configure terminal` -> `vlan 20` -> `name MARKETING` -> `end`. Creating the VLAN in the database brings the already-configured access port Fa0/5 out of its inactive state.

## 8. Verification

```
show vlan brief
```

VLAN 20 is listed as active and Fa0/5 appears in its port list; `show interfaces fa0/5 switchport` no longer reports 'Access Mode VLAN: 20 (Inactive)'.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C001
```
…or pick it on the **Diagnose** page of the app.
