# Fault injection — C030

**Fault:** SSID mismatch with hidden network

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Laptop-B never sees any 'CorpWiFi' network in its scan list and cannot connect.

## What the fault actually is

The AP's SSID is hidden (`no guest-mode`) and Laptop-B's manually-entered profile name "CorpWifi_5G" does not exactly match the real SSID "CorpWiFi-5G" (case and hyphen/underscore differ), so it never matches a hidden network. Fix: correct Laptop-B's saved SSID to exactly "CorpWiFi-5G".

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
