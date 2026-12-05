# C025 — Missing inside/outside interface designation

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | NAT |
| Severity | High |
| Difficulty | moderate |
| OSI layer | Layer 3 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 should PAT-overload all inside VLANs (192.168.0.0/16) out Serial0/1/0 (ISP link) using access-list 1.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Missing inside/outside interface designation** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

No internal host can reach the internet; internal-to-internal traffic is unaffected.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Neither `ip nat inside` (on the LAN subinterfaces) nor `ip nat outside` (on Serial0/1/0) has been applied, so NAT never triggers despite the translation rule existing. Fix: add `ip nat inside` to each VLAN subinterface and `ip nat outside` to Serial0/1/0.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Mark the interfaces: on the LAN subinterface `ip nat inside`, on the WAN interface `ip nat outside`. Without both, NAT never engages.

## 8. Verification

```
show ip nat translations
```

Translation entries appear for inside hosts and outbound connectivity works.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C025
```
…or pick it on the **Diagnose** page of the app.
