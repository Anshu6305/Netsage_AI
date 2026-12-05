# Fault injection — C031

**Fault:** SSID mapped to wrong VLAN

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Devices connecting to 'CorpWiFi' receive a 192.168.50.0/24 address (the guest range) instead of 192.168.10.0/24 and cannot reach staff file shares.

## What the fault actually is

The 'CorpWiFi' SSID is bound to VLAN 50 (guest) instead of VLAN 10 (staff). Fix: change the CorpWiFi SSID's VLAN binding to `vlan 10` on Dot11Radio0.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
