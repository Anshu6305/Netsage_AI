# C030 — SSID mismatch with hidden network

**Provenance: `synthetic_evaluation`. NOT reproducible in Packet Tracer.** The fault is technically real and the case is coherent, but Packet Tracer cannot produce this evidence. The reason is given under *Reproducibility* below. Use this case to evaluate the pipeline, not to demonstrate a lab.

| | |
| --- | --- |
| Category | Wireless |
| Severity | Low |
| Difficulty | moderate |
| OSI layer | Layer 1/2 |
| Provenance | `synthetic_evaluation` |

## 1. Topology

AP broadcasts SSID 'CorpWiFi-5G' with broadcast disabled (hidden); client should be manually configured to match exactly.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**SSID mismatch with hidden network** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Laptop-B never sees any 'CorpWiFi' network in its scan list and cannot connect.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

The AP's SSID is hidden (`no guest-mode`) and Laptop-B's manually-entered profile name "CorpWifi_5G" does not exactly match the real SSID "CorpWiFi-5G" (case and hyphen/underscore differ), so it never matches a hidden network. Fix: correct Laptop-B's saved SSID to exactly "CorpWiFi-5G".

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Correct Laptop-B's manually entered SSID to exactly 'CorpWiFi-5G'. Leave the SSID hidden -- `no guest-mode` is the intended design here, not the fault.

## 8. Verification

```
show dot11 associations
```

Laptop-B associates to CorpWiFi-5G while the SSID remains non-broadcast.

## Reproducibility

Same reason as C029: autonomous-AP IOS evidence (`guest-mode` under an SSID stanza) that Packet Tracer's AP-PT does not emit.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C030
```
…or pick it on the **Diagnose** page of the app.
