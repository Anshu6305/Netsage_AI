# C014 — ACL blocking DNS (port 53)

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DNS |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3/4 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

DNS server 192.168.99.10 is reachable at Layer 3; VLAN 20 client traffic is filtered by ACL 120 applied inbound on R1 Gi0/0.20.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**ACL blocking DNS (port 53)** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-H can ping the DNS server IP directly but every `nslookup`/hostname lookup times out.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

ACL 120 permits HTTP/HTTPS/ICMP but has no permit entry for DNS (UDP/TCP 53), so DNS queries hit the implicit/explicit deny. Fix: add `permit udp any any eq 53` (and `permit tcp any any eq 53`) to ACL 120.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `ip access-list extended 120` -> insert `permit udp 192.168.20.0 0.0.0.255 host 192.168.99.10 eq 53` (and the tcp/53 equivalent) ahead of the implicit deny.

## 8. Verification

```
show access-lists 120
```

The DNS permit entry is present with a rising match counter, and VLAN 20 clients resolve names.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C014
```
…or pick it on the **Diagnose** page of the app.
