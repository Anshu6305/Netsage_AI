# C022 — ACL applied in wrong direction

**Provenance: `reproducible_lab_scenario`.** The command output for this case was authored, not captured. The topology, the initial configuration and the injected fault are all things Packet Tracer genuinely supports, so you can rebuild this lab and confirm the evidence for yourself. Until you do, treat the output below as a faithful reconstruction rather than a capture.

| | |
| --- | --- |
| Category | ACL |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 3/4 |
| Provenance | `reproducible_lab_scenario` |

## 1. Topology

R1 Gi0/0.30 is the VLAN 30 gateway. ACL 102 (`permit tcp any any established`) is meant to be applied OUTBOUND on Gi0/0.30, so that only return traffic for sessions VLAN 30 clients started is allowed back in, and unsolicited inbound connections are dropped.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**ACL applied in wrong direction** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

VLAN 30 clients cannot reach anything outside their own subnet. Every new connection times out immediately, including plain web browsing, while hosts in other VLANs are unaffected.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

ACL 102 is applied `in` on Gi0/0.30 instead of `out`. Applied inbound it filters traffic VLAN 30 clients are sending, and a client's opening TCP SYN has no ACK bit set, so it does not match `established` and is dropped by the implicit deny - no session can ever start. The zero match count on entry 10 confirms nothing is getting through. Fix: remove `ip access-group 102 in` and apply `ip access-group 102 out` on Gi0/0.30.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Re-apply the ACL in the correct direction: on Gi0/0.30, `no ip access-group 102 in` then `ip access-group 102 out`. The ACL itself needs no change.

## 8. Verification

```
show ip interface gi0/0.30
```

'Outgoing access list is 102' with 'Inbound access list is not set', and VLAN 30 clients can open new sessions again while unsolicited inbound connections are still dropped.

## Reproducibility

Authored for this project, but the topology, the initial configuration and the injected fault are all supported by Packet Tracer. A reviewer can rebuild it from the lab spec and confirm the evidence independently.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C022
```
…or pick it on the **Diagnose** page of the app.
