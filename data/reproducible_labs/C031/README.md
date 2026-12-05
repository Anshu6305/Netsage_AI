# C031 — SSID mapped to wrong VLAN

**Provenance: `synthetic_evaluation`. NOT reproducible in Packet Tracer.** The fault is technically real and the case is coherent, but Packet Tracer cannot produce this evidence. The reason is given under *Reproducibility* below. Use this case to evaluate the pipeline, not to demonstrate a lab.

| | |
| --- | --- |
| Category | Wireless |
| Severity | Medium |
| Difficulty | moderate |
| OSI layer | Layer 2 |
| Provenance | `synthetic_evaluation` |

## 1. Topology

SSID 'CorpWiFi' should map to VLAN 10 (staff) via the AP's dot11 association; SSID 'GuestWiFi' should map to VLAN 50 (guest).

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**SSID mapped to wrong VLAN** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Devices connecting to 'CorpWiFi' receive a 192.168.50.0/24 address (the guest range) instead of 192.168.10.0/24 and cannot reach staff file shares.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The 'CorpWiFi' SSID is bound to VLAN 50 (guest) instead of VLAN 10 (staff). Fix: change the CorpWiFi SSID's VLAN binding to `vlan 10` on Dot11Radio0.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

On the AP: `interface Dot11Radio0` -> `ssid CorpWiFi` -> `vlan 10`.

## 8. Verification

```
show dot11 associations  then check a staff client's address
```

Staff clients on CorpWiFi receive 192.168.10.0/24 addresses and reach staff shares.

## Reproducibility

Per-SSID VLAN binding under `interface Dot11Radio0` is an autonomous-AP IOS feature. Packet Tracer's AP-PT does not support multiple SSID-to-VLAN mappings, so neither the configuration nor the evidence is reproducible there.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C031
```
…or pick it on the **Diagnose** page of the app.
