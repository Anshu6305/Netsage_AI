# C018 — OSPF neighbor down - network statement mismatch

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Routing |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 and R2 should form an OSPF area 0 adjacency over the 10.0.0.0/30 WAN link.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**OSPF neighbor down - network statement mismatch** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

203.0.113.0/24 (R2 LAN) is missing from R1's routing table; direct WAN link ping to 10.0.0.2 succeeds.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

R1 advertises the WAN link in OSPF area 0 while R2 advertises the same link in area 1 -- area mismatch prevents the neighbor adjacency from forming. Fix: configure both routers' `network 10.0.0.0 0.0.0.3` statement under the same area (area 0).

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R2: `router ospf 1` -> `no network 10.0.0.0 0.0.0.3 area 1` -> `network 10.0.0.0 0.0.0.3 area 0`. Both ends of a link must be in the same area.

## 8. Verification

```
show ip ospf neighbor
```

R2 appears in FULL/DR or FULL/BDR state and 203.0.113.0/24 shows as an 'O' route in `show ip route` on R1.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C018
```
…or pick it on the **Diagnose** page of the app.
