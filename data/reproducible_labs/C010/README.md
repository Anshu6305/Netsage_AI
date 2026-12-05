# C010 — DHCP pool network mismatch

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DHCP |
| Severity | Medium |
| Difficulty | easy |
| OSI layer | Layer 7 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

VLAN 30 hosts (192.168.30.0/24) should lease from pool VLAN30-POOL.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**DHCP pool network mismatch** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-F on VLAN 30 receives an address in the 192.168.13.0/24 range, cannot reach anything on the local segment.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The DHCP pool's network statement (192.168.13.0/24) was typo'd and does not match VLAN 30's actual subnet (192.168.30.0/24). Fix: `network 192.168.30.0 255.255.255.0` and matching `default-router 192.168.30.1` in pool VLAN30-POOL.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `ip dhcp pool VLAN30-POOL` -> `network 192.168.30.0 255.255.255.0` -> `default-router 192.168.30.1`. Then have PC-F release and renew.

## 8. Verification

```
show ip dhcp binding
```

Bindings are issued from 192.168.30.0/24 and PC-F's gateway is on its own subnet.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C010
```
…or pick it on the **Diagnose** page of the app.
