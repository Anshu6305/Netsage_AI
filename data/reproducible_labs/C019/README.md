# C019 — Wrong next-hop on static route

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | Routing |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 static route to remote subnet 172.16.5.0/24 should point out the WAN link toward R2 (10.0.0.2).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Wrong next-hop on static route** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Traffic to 172.16.5.0/24 is black-holed; `show ip route` lists the route but pings fail and the route ages without ARP resolution.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The static route's next-hop (10.0.0.6) is not a live address on the 10.0.0.0/30 WAN link (R2's real WAN IP is 10.0.0.2), so the next hop never resolves. Fix: `ip route 172.16.5.0 255.255.255.0 10.0.0.2` (correct next hop, or replace `no ip route ...10.0.0.6`).

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `no ip route 172.16.5.0 255.255.255.0 10.0.0.6` then `ip route 172.16.5.0 255.255.255.0 10.0.0.2`.

## 8. Verification

```
show ip route static  then  ping a host in 172.16.5.0/24
```

The static route reads 'via 10.0.0.2' and end-to-end pings succeed.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C019
```
…or pick it on the **Diagnose** page of the app.
