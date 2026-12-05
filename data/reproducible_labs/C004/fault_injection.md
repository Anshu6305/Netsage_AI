# Fault injection — C004

**Fault:** Native VLAN mismatch on trunk

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Intermittent connectivity for untagged traffic and CDP native VLAN mismatch messages logged on both switches; VLAN 10 and 20 traffic across the trunk is unaffected.

## What the fault actually is

Native VLAN mismatch: SW1 Gi0/2 uses native VLAN 1 while SW3 Gi0/1 uses native VLAN 99. Fix: set matching native VLAN on both ends with `switchport trunk native vlan <id>`.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
