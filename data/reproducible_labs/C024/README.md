# C024 — ACL applied to wrong interface

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | ACL |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3/4 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

ACL 104 (deny guest VLAN 50 from reaching 192.168.10.0/24 HR subnet) was intended for Gi0/0.50 (guest VLAN interface).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**ACL applied to wrong interface** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Guest VLAN 50 devices can still reach the HR subnet; meanwhile VLAN 10 (HR) users report they can't reach some of their own internal resources.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

ACL 104 was applied inbound on Gi0/0.10 (the HR/VLAN 10 interface) instead of Gi0/0.50 (the guest VLAN interface it was written for), so it filters the wrong population. Fix: remove `ip access-group 104 in` from Gi0/0.10 and apply it on Gi0/0.50 instead.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Remove the ACL from the interface it was applied to in error and apply it to the intended interface with `ip access-group <acl> in`.

## 8. Verification

```
show ip interface <intended-interface>
```

The ACL is listed on the intended interface only, and the unintended blocking stops.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C024
```
…or pick it on the **Diagnose** page of the app.
