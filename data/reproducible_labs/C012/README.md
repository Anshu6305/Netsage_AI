# C012 — DHCP service disabled

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DHCP |
| Severity | Critical |
| Difficulty | easy |
| OSI layer | Layer 7 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 is configured as the DHCP server for VLAN 10/20/30 pools.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**DHCP service disabled** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

No clients anywhere in the network can obtain a DHCP lease; static-IP hosts are unaffected.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

DHCP service is globally disabled on R1 (`no service dhcp`). Fix: enable it with `service dhcp` in global configuration mode.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `configure terminal` -> `service dhcp`.

## 8. Verification

```
show ip dhcp binding
```

Clients start appearing in the binding table again; `show running-config | include dhcp` no longer shows `no service dhcp`.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C012
```
…or pick it on the **Diagnose** page of the app.
