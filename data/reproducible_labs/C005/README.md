# C005 — Wrong default gateway on host

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Gateway |
| Severity | High |
| Difficulty | easy |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

PC-C (192.168.10.15/24) on VLAN 10; R1 Gi0/0.10 is 192.168.10.1 (VLAN 10 gateway).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Wrong default gateway on host** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-C can ping/reach other VLAN 10 hosts but cannot reach any off-subnet address, including the default gateway itself.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

PC-C's default gateway (192.168.10.254) does not match the router's actual VLAN 10 interface address (192.168.10.1). Fix: correct the PC's default gateway to 192.168.10.1.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On PC-C, change the default gateway from 192.168.10.254 to 192.168.10.1. No router-side change is required -- R1's Gi0/0.10 is already correct.

## 8. Verification

```
PC-C> ping 192.168.10.1  then  PC-C> ping 192.168.20.10
```

Both pings reply. `show ip` on PC-C reports 'Default Gateway: 192.168.10.1'.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C005
```
…or pick it on the **Diagnose** page of the app.
