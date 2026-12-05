# C020 — Passive-interface suppressing updates

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Routing |
| Severity | Low |
| Difficulty | hard |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 runs OSPF; Gi0/0.20 (VLAN 20 LAN) should stay passive but the WAN Serial0/0/0 link to R2 must actively exchange hellos.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Passive-interface suppressing updates** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

VLAN 20 hosts have full connectivity, but R2 never learns 192.168.20.0/24 and R1/R2 OSPF neighbor relationship keeps flapping.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

`passive-interface Serial0/0/0` was applied to the WAN link instead of the LAN interface, so OSPF hellos never leave Serial0/0/0 and the R1-R2 adjacency cannot form. Fix: remove `passive-interface Serial0/0/0` and instead apply `passive-interface GigabitEthernet0/0.20` on the LAN-only interface.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `router ospf 1` -> `no passive-interface Serial0/0/0` -> `passive-interface GigabitEthernet0/0.20`. The LAN edge should be passive; the WAN link must not be.

## 8. Verification

```
show ip ospf neighbor  then  show ip route (on R2)
```

R1 and R2 reach FULL adjacency and R2 lists 192.168.20.0/24 as an 'O' route.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C020
```
…or pick it on the **Diagnose** page of the app.
