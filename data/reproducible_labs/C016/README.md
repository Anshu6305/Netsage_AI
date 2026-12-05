# C016 — Stale static DNS on client

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DNS |
| Severity | Low |
| Difficulty | easy |
| OSI layer | Layer 7 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

Network DNS server was migrated from 192.168.99.5 to 192.168.99.10; PC-I was statically configured (not DHCP) and never updated.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Stale static DNS on client** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-I cannot resolve any internal or external hostnames; other DHCP-assigned PCs on the same VLAN resolve names fine.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

PC-I is statically pointed at the old, decommissioned DNS server (192.168.99.5) instead of the current one (192.168.99.10). Fix: update PC-I's static DNS setting to 192.168.99.10 (or switch it to DHCP).

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On PC-I, change the static DNS server from 192.168.99.5 to 192.168.99.10 -- or switch the host to DHCP so it tracks future migrations automatically.

## 8. Verification

```
PC-I> nslookup fileserver.corp.local
```

The lookup succeeds and returns 192.168.99.15.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C016
```
…or pick it on the **Diagnose** page of the app.
