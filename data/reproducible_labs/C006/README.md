# C006 — Gateway subinterface down

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Gateway |
| Severity | Critical |
| Difficulty | easy |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 Gi0/0 is the router-on-a-stick trunk to SW1; Gi0/0.10 (VLAN10) = 192.168.10.1, Gi0/0.20 (VLAN20) = 192.168.20.1.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Gateway subinterface down** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

All VLAN 10 hosts lost inter-VLAN and internet access simultaneously; VLAN 20 is unaffected.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Subinterface Gi0/0.10 (the VLAN 10 gateway) is administratively shut down. Fix: `no shutdown` on Gi0/0.10.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `interface gigabitethernet0/0.10` -> `no shutdown`.

## 8. Verification

```
show ip interface brief
```

GigabitEthernet0/0.10 shows status 'up' and protocol 'up'; VLAN 10 hosts can reach 192.168.10.1 again.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C006
```
…or pick it on the **Diagnose** page of the app.
