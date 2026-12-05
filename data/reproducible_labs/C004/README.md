# C004 — Native VLAN mismatch on trunk

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | VLAN |
| Severity | Low |
| Difficulty | moderate |
| OSI layer | Layer 2 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

Trunk link between SW1 Gi0/2 and SW3 Gi0/1 carries VLANs 1,10,20,30.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Native VLAN mismatch on trunk** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Intermittent connectivity for untagged traffic and CDP native VLAN mismatch messages logged on both switches; VLAN 10 and 20 traffic across the trunk is unaffected.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Native VLAN mismatch: SW1 Gi0/2 uses native VLAN 1 while SW3 Gi0/1 uses native VLAN 99. Fix: set matching native VLAN on both ends with `switchport trunk native vlan <id>`.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Agree one native VLAN for the link. On SW1: `interface gi0/2` -> `switchport trunk native vlan 99` (or set SW3's Gi0/1 back to 1). Both ends must match.

## 8. Verification

```
show interfaces trunk
```

Both switches report the same Native vlan value and the %CDP-4-NATIVE_VLAN_MISMATCH log messages stop.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C004
```
…or pick it on the **Diagnose** page of the app.
