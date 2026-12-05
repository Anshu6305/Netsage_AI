# C009 — DHCP pool exhausted

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | DHCP |
| Severity | High |
| Difficulty | moderate |
| OSI layer | Layer 7 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 DHCP pool VLAN20-POOL serves 192.168.20.0/24, network sized to only 30 addresses.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**DHCP pool exhausted** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

New PCs joining VLAN 20 fail to obtain an IP address (stuck on Automatic Private IP / 'DHCP request failed'); existing leased PCs are unaffected.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The pool's network is configured as a /27 (255.255.255.224, 30 usable) but VLAN 20 has more than 30 hosts, so the pool is fully leased out. Fix: widen the pool network to 255.255.255.0 (/24) to match the intended VLAN 20 subnet size.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On R1: `ip dhcp pool VLAN20-POOL` -> `network 192.168.20.0 255.255.255.0`, keeping `ip dhcp excluded-address 192.168.20.1 192.168.20.9` so statics stay protected.

## 8. Verification

```
show ip dhcp pool VLAN20-POOL
```

'Total addresses' rises to 254 and 'Leased addresses' is well below it; new clients lease successfully.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C009
```
…or pick it on the **Diagnose** page of the app.
