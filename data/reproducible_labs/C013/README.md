# C013 — Wrong DNS server pushed via DHCP

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DNS |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 7 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

DHCP pool VLAN10-POOL should hand out dns-server 192.168.99.10 (internal DNS).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Wrong DNS server pushed via DHCP** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC-G can ping 192.168.99.10 and any IP address directly, but `ping fileserver.corp.local` and browsing by hostname fail with 'Pinging ... could not find host'.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The pool hands out 8.8.8.8 (public DNS, unreachable from this isolated lab topology) instead of the internal DNS server 192.168.99.10, so internal-zone names can't resolve. Fix: `dns-server 192.168.99.10` in pool VLAN10-POOL.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `ip dhcp pool VLAN10-POOL` -> `dns-server 192.168.99.10`. The client needs no manual change -- it will pick the new server up on lease renewal.

## 8. Verification

```
PC-G> ipconfig /renew  then  PC-G> nslookup fileserver.corp.local
```

PC-G's DNS Server reads 192.168.99.10 and the lookup returns 192.168.99.15.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C013
```
…or pick it on the **Diagnose** page of the app.
