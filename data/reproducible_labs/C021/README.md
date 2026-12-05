# C021 — Missing permit entry (implicit deny)

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | ACL |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3/4 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

ACL 101 on R1 Gi0/0.10 (inbound) should allow VLAN 10 to reach the file server on 192.168.99.15 over SMB (TCP 445).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Missing permit entry (implicit deny)** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

VLAN 10 hosts can browse the intranet web server (HTTP) but cannot connect to the file share; ping to the file server IP succeeds.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

ACL 101 permits HTTP and ICMP to the file server but has no rule allowing TCP 445 (SMB), so SMB traffic hits the implicit/explicit deny at the end. Fix: add `permit tcp any host 192.168.99.15 eq 445` above the deny line.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Add the missing permit ahead of the implicit deny, e.g. `ip access-list extended 101` -> `permit tcp 192.168.10.0 0.0.0.255 host 192.168.99.15 eq 445`.

## 8. Verification

```
show access-lists 101
```

The new entry is present and its match counter increments as clients connect.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C021
```
…or pick it on the **Diagnose** page of the app.
