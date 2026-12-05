# Fault injection — C001

**Fault:** VLAN not created on switch

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-A has no connectivity to anything, including other VLAN 20 hosts on the same switch.

## What the fault actually is

VLAN 20 does not exist in the switch's VLAN database, so Fa0/5 (assigned to VLAN 20) is operationally inactive. Fix: create VLAN 20 with `vlan 20` / `name <name>` in config mode.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
