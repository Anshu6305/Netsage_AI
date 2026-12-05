# Fault injection — C025

**Fault:** Missing inside/outside interface designation

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

No internal host can reach the internet; internal-to-internal traffic is unaffected.

## What the fault actually is

Neither `ip nat inside` (on the LAN subinterfaces) nor `ip nat outside` (on Serial0/1/0) has been applied, so NAT never triggers despite the translation rule existing. Fix: add `ip nat inside` to each VLAN subinterface and `ip nat outside` to Serial0/1/0.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
