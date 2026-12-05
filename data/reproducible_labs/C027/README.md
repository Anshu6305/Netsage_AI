# C027 — Static NAT port conflict

**Provenance: `synthetic_evaluation`. NOT reproducible in Packet Tracer.** The fault is technically real and the case is coherent, but Packet Tracer cannot produce this evidence. The reason is given under *Reproducibility* below. Use this case to evaluate the pipeline, not to demonstrate a lab.

| | |
| --- | --- |
| Category | NAT |
| Severity | Medium |
| Difficulty | hard |
| OSI layer | Layer 3/4 |
| Provenance | `synthetic_evaluation` |

## 1. Topology

Two internal servers are each statically NATed to the same public port for different services: web server (TCP 80) and a second internal app also mapped to public TCP 80.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Static NAT port conflict** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

External users reach the web server fine on port 80, but requests intended for the second app never arrive; the app owner reports total outage from outside.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Two static NAT entries both map to the same outside address/port (203.0.113.1:80); the second entry can't coexist and effectively shadows/conflicts with the first. Fix: use a distinct outside port for the second app, e.g. `ip nat inside source static tcp 192.168.99.30 80 203.0.113.1 8080`.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Remove the conflicting static NAT entry and re-map the second server to a different outside port (or a different outside address).

## 8. Verification

```
show ip nat translations
```

Each inside server has its own unambiguous outside address/port pair.

## Reproducibility

Depends on how IOS shadows a second static NAT entry that reuses an outside address/port pair. Packet Tracer does not model that contention faithfully, so the observed behaviour cannot be reproduced there.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C027
```
…or pick it on the **Diagnose** page of the app.
