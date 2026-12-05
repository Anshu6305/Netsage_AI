# Fault injection — C020

**Fault:** Passive-interface suppressing updates

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

VLAN 20 hosts have full connectivity, but R2 never learns 192.168.20.0/24 and R1/R2 OSPF neighbor relationship keeps flapping.

## What the fault actually is

`passive-interface Serial0/0/0` was applied to the WAN link instead of the LAN interface, so OSPF hellos never leave Serial0/0/0 and the R1-R2 adjacency cannot form. Fix: remove `passive-interface Serial0/0/0` and instead apply `passive-interface GigabitEthernet0/0.20` on the LAN-only interface.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
