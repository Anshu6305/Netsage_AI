# C029 — Security/passphrase mismatch

**Provenance: `synthetic_evaluation`. NOT reproducible in Packet Tracer.** The fault is technically real and the case is coherent, but Packet Tracer cannot produce this evidence. The reason is given under *Reproducibility* below. Use this case to evaluate the pipeline, not to demonstrate a lab.

| | |
| --- | --- |
| Category | Wireless |
| Severity | Medium |
| Difficulty | easy |
| OSI layer | Layer 1/2 |
| Provenance | `synthetic_evaluation` |

## 1. Topology

WLAN 'CorpWiFi' on the AP is configured for WPA2-PSK; Laptop-A is being connected with the passphrase from an old handout.

Full detail and the reconstructed configuration: [`topology.md`](topology.md).

## 2. Initial configuration

See [`topology.md`](topology.md). Build it, and confirm the network works before introducing the fault.

## 3. Fault to introduce

**Security/passphrase mismatch** — see [`fault_injection.md`](fault_injection.md).

## 4. Expected symptom

Laptop-A sees the 'CorpWiFi' SSID but repeatedly fails to associate ('incorrect password' / authentication failure); other laptops using the current passphrase connect fine.

## 5. Commands to collect evidence

See [`show_commands.txt`](show_commands.txt). The capture this case diagnoses is [`evidence.txt`](evidence.txt).

## 6. Expected diagnosis

Laptop-A is using an outdated passphrase; the AP's configured WPA2-PSK key is 'N3tSage2026!', which no longer matches what was entered on the client. Fix: reconfigure Laptop-A's saved Wi-Fi profile with the current passphrase.

## 7. Fix

> Recommendation only — NetSage AI never applies configuration.

Update Laptop-A's saved Wi-Fi profile with the AP's current WPA2 passphrase. The AP configuration is correct and should not be changed.

## 8. Verification

```
show dot11 associations
```

Laptop-A's MAC appears in the association table and it receives an address on the SSID's VLAN.

## Reproducibility

The evidence is autonomous-AP IOS (`dot11` SSID stanzas, `show dot11 associations`). Packet Tracer's AP-PT is configured through a GUI and does not produce this CLI output. The WPA2 passphrase-mismatch fault itself is real and can be demonstrated in Packet Tracer, but not with this evidence.

## Run this case in NetSage AI

```bash
python3 scripts/run_diagnosis.py --cases C029
```
…or pick it on the **Diagnose** page of the app.
