# C028 — NAT overload rule references wrong outside interface

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | NAT |
| Severity | Low |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 has two WAN-facing interfaces: Serial0/1/0 (active ISP link, 203.0.113.1) and Serial0/2/0 (backup, currently down). NAT overload should use the active link.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**NAT overload rule references wrong outside interface** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Internal hosts get 'Destination host unreachable' for all internet traffic even though Serial0/1/0 shows up/up with a valid public IP.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The NAT overload statement points at Serial0/2/0, which is administratively down and has no IP, instead of the active Serial0/1/0 link. Fix: `ip nat inside source list 1 interface Serial0/1/0 overload`.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Point the overload rule at the interface that is actually up and carrying the default route: `ip nat inside source list 1 interface Serial0/1/0 overload`, and remove the stale statement.

## 8. Verification

```
show ip nat translations
```

Inside hosts appear translated behind the Serial0/1/0 address.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C028
```
…or pick it on the **Diagnose** page of the app.
