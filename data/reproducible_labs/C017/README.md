# C017 — Missing static route

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Routing |
| Severity | High |
| Difficulty | easy |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 (192.168.10.0/24, 192.168.20.0/24 local) connects to R2 (203.0.113.0/24 remote LAN) via a WAN link 10.0.0.0/30.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Missing static route** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

VLAN 10/20 hosts can reach R2's WAN interface (10.0.0.2) but not any host on R2's 203.0.113.0/24 LAN.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

R1 has no route (static or dynamic) to 203.0.113.0/24, so return traffic from R2's LAN is dropped at R1. Fix: `ip route 203.0.113.0 255.255.255.0 10.0.0.2` on R1 (or enable a routing protocol).

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `ip route 203.0.113.0 255.255.255.0 10.0.0.2` (or advertise the network in the IGP if one is in use).

## 8. Verification

```
show ip route
```

An 'S 203.0.113.0/24 [1/0] via 10.0.0.2' entry appears and VLAN hosts can reach R2's LAN.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C017
```
…or pick it on the **Diagnose** page of the app.
