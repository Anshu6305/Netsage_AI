# Fault injection — C012

**Fault:** DHCP service disabled

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

No clients anywhere in the network can obtain a DHCP lease; static-IP hosts are unaffected.

## What the fault actually is

DHCP service is globally disabled on R1 (`no service dhcp`). Fix: enable it with `service dhcp` in global configuration mode.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
