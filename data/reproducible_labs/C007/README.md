# C007 — Duplicate gateway IP

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Gateway |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 Gi0/0.30 should be the sole 192.168.30.1 device (VLAN 30 gateway). A misconfigured server NIC was also statically set to 192.168.30.1.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Duplicate gateway IP** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

VLAN 30 hosts see intermittent gateway reachability; some pings to .1 succeed, others fail or return replies from an unexpected MAC address.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

IP address conflict: a server NIC is statically configured with 192.168.30.1, duplicating R1's gateway address. Fix: remove the static IP from the server (or reassign it) so only R1's Gi0/0.30 owns 192.168.30.1.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Trace MAC 001a.2b3c.4d5e to its switch port, then reassign that server's NIC to an unused address in 192.168.30.0/24. Do not change R1 -- the router is the legitimate owner of 192.168.30.1.

## 8. Verification

```
show arp | include 192.168.30.1
```

Exactly one MAC (R1's 00E0.F7B2.0A01) answers for 192.168.30.1, and PC-D's arp -a shows a single stable entry.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C007
```
…or pick it on the **Diagnose** page of the app.
