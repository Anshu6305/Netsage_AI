# Fault injection — C002

**Fault:** VLAN not allowed on trunk

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Hosts in VLAN 30 on SW1 cannot reach the VLAN 30 server on SW2; VLAN 30 hosts on SW1 can reach each other locally.

## What the fault actually is

VLAN 30 is missing from the trunk's allowed-VLAN list on Gi0/1, so VLAN 30 traffic is pruned at the trunk. Fix: `switchport trunk allowed vlan add 30` on the Gi0/1 trunk port(s).

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
