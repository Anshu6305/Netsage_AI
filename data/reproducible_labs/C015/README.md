# C015 — Wrong A record / typo in DNS zone

**Provenance: `synthetic_evaluation`. NOT reproducible in Packet Tracer.** The fault is technically real and the case is coherent, but Packet Tracer cannot produce this evidence. The reason is given under *Reproducibility* below. Use this case to evaluate the pipeline, not to demonstrate a lab.

| | |
| --- | --- |
| Category | DNS |
| Severity | Low |
| Difficulty | easy |
| OSI layer | Layer 7 |
| Provenance | `synthetic_evaluation` |

## 1. Topology

DNS server should resolve intranet.corp.local to 192.168.99.20 (the intranet web server).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Wrong A record / typo in DNS zone** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

`nslookup intranet.corp.local` succeeds but returns 192.168.99.2 (the old server's decommissioned address); browsing the site fails.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The A record for intranet.corp.local still points to the retired address 192.168.99.2 instead of the current server at 192.168.99.20. Fix: update the host entry/A record to 192.168.99.20.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On the DNS server, correct the A record for intranet.corp.local from 192.168.99.2 to 192.168.99.20 (the live intranet server).

## 8. Verification

```
PC-H> nslookup intranet.corp.local
```

The lookup returns 192.168.99.20 and the site loads.

## Reproducibility

The evidence is styled as `show hosts` output from an IOS device acting as a DNS server. Packet Tracer's Server-PT holds DNS records in a GUI service panel and emits no equivalent CLI output, so this capture cannot be reproduced there. The underlying fault - a stale A record - is real and the case is technically coherent; only the evidence format is not reproducible.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C015
```
…or pick it on the **Diagnose** page of the app.
