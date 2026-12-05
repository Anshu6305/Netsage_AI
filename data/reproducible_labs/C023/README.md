# C023 — ACL statement ordering blocks intended traffic

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | ACL |
| Severity | Low |
| Difficulty | hard |
| OSI layer | Layer 3/4 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

ACL 103 should deny Telnet from the guest VLAN but permit all other guest VLAN traffic to the internet.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**ACL statement ordering blocks intended traffic** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Guest VLAN devices cannot reach any external website; only Telnet should have been blocked.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

A blanket `deny ip any any` sits at sequence 10, above the rules that express the actual policy. ACLs are evaluated top-down and stop at the first match, so entry 10 drops every packet and entries 20 and 30 are never reached - their zero match counters prove it. The entries themselves are correct; their order is not. Fix: remove the stray blanket deny with `no 10` under `ip access-list extended 103`, leaving deny-Telnet then permit-everything-else.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Remove the stray blanket deny that shadows the real policy: `ip access-list extended 103` -> `no 10`. That leaves `deny tcp any any eq 23` followed by `permit ip any any`, which is the intended order.

## 8. Verification

```
show access-lists 103
```

Entry 10 is gone; the deny-Telnet and permit-everything-else entries now show rising match counters, and guest devices reach the internet while Telnet stays blocked.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C023
```
…or pick it on the **Diagnose** page of the app.
