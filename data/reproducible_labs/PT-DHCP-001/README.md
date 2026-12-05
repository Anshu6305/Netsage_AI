# PT-DHCP-001 — DHCP service globally disabled

**Provenance: `verified_packet_tracer`.** This case was built and broken in a real Cisco Packet Tracer session. Screenshots of that session are included with the case. Rebuild it from the steps below and you will see the same output.

| | |
| --- | --- |
| Category | DHCP |
| Severity | Critical |
| Difficulty | easy |
| OSI layer | Layer 7 |
| Provenance | `verified_packet_tracer` |

## 1. Topology

Router0 (Cisco 1841) FastEthernet0/0 is 192.168.10.1/255.255.255.0 and acts as both default gateway and DHCP server for the segment. PC0 -> Switch0 (copper straight-through) -> Router0 Fa0/0 (copper straight-through) There is no separate DHCP server and no relay in this topology.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**DHCP service globally disabled** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

PC0 Desktop > IP Configuration > DHCP returns 'DHCP request failed.' and no address is assigned.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

DHCP service is globally disabled on the router (`no service dhcp`), so the router will not answer DHCP DISCOVER even though the pool TESTPOOL is present and correctly configured.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Router0: configure terminal -> service dhcp -> end

## 8. Verification

```
show running-config | include service dhcp
```

The line 'no service dhcp' is gone from the running configuration, and PC0's Desktop > IP Configuration > DHCP now reports 'DHCP request successful.' with an address in 192.168.10.0/24 and gateway 192.168.10.1.

## Reproducibility

Captured from a real Packet Tracer session; see the case's lab_spec.md to rebuild it.

## Original session material

Screenshots, the original lab instructions and the transcribed captures live in [`data/real_lab_cases/PT-DHCP-001`](../../../data/real_lab_cases/PT-DHCP-001).

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases PT-DHCP-001
```
…or pick it on the **Diagnose** page of the app.
