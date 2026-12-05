# C008 — Gateway on wrong subnet (mask mismatch)

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Gateway |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

PC-E should be 192.168.40.20/24 with gateway 192.168.40.1 (R1 Gi0/0.40).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Gateway on wrong subnet (mask mismatch)** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-E cannot reach the gateway or any off-subnet host; local VLAN 40 hosts also unreachable.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Subnet mask 255.255.255.192 (/26) puts 192.168.40.20 in the 192.168.40.0/26 block (usable .1-.62 belongs to a different logical segment than intended /24 design), placing the configured gateway and host on inconsistent addressing versus the rest of VLAN 40 which uses /24. Fix: correct PC-E's mask to 255.255.255.0 to match the VLAN 40 /24 design.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On PC-E, correct the subnet mask from 255.255.255.192 to 255.255.255.0. R1's Gi0/0.40 already carries the correct /24 and must be left alone.

## 8. Verification

```
PC-E> show ip  then  PC-E> ping 192.168.40.1
```

Subnet Mask reads 255.255.255.0 and the gateway ping replies.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C008
```
…or pick it on the **Diagnose** page of the app.
