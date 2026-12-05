# C032 — Guest SSID not isolated from internal VLAN

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Wireless |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3/4 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

GuestWiFi (VLAN 50, 192.168.50.0/24) should be isolated by ACL 150 from reaching internal subnets, including the file server on VLAN 99.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Guest SSID not isolated from internal VLAN** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

A guest laptop on 'GuestWiFi' successfully reaches and browses the internal file server (192.168.99.15) -- a security exposure flagged during a routine check, not a user complaint.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

ACL 150 exists and correctly denies guest-to-internal traffic, but it was never applied to Gi0/0.50 (`ip access-group 150 in` is missing), so guest traffic is not filtered at all. Fix: apply `ip access-group 150 in` on Gi0/0.50.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `interface gigabitethernet0/0.50` -> `ip access-group 150 in`. The ACL itself is already correct.

## 8. Verification

```
show ip interface gi0/0.50
```

'Inbound access list is 150' and a guest client can no longer reach 192.168.99.0/24 while internet access still works.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C032
```
…or pick it on the **Diagnose** page of the app.
