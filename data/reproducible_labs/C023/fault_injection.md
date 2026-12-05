# Fault injection — C023

**Fault:** ACL statement ordering blocks intended traffic

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Guest VLAN devices cannot reach any external website; only Telnet should have been blocked.

## What the fault actually is

A blanket `deny ip any any` sits at sequence 10, above the rules that express the actual policy. ACLs are evaluated top-down and stop at the first match, so entry 10 drops every packet and entries 20 and 30 are never reached - their zero match counters prove it. The entries themselves are correct; their order is not. Fix: remove the stray blanket deny with `no 10` under `ip access-list extended 103`, leaving deny-Telnet then permit-everything-else.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
