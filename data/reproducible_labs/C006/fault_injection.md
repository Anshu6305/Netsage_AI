# Fault injection — C006

**Fault:** Gateway subinterface down

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

All VLAN 10 hosts lost inter-VLAN and internet access simultaneously; VLAN 20 is unaffected.

## What the fault actually is

Subinterface Gi0/0.10 (the VLAN 10 gateway) is administratively shut down. Fix: `no shutdown` on Gi0/0.10.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
