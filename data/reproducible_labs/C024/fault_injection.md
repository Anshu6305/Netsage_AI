# Fault injection — C024

**Fault:** ACL applied to wrong interface

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Guest VLAN 50 devices can still reach the HR subnet; meanwhile VLAN 10 (HR) users report they can't reach some of their own internal resources.

## What the fault actually is

ACL 104 was applied inbound on Gi0/0.10 (the HR/VLAN 10 interface) instead of Gi0/0.50 (the guest VLAN interface it was written for), so it filters the wrong population. Fix: remove `ip access-group 104 in` from Gi0/0.10 and apply it on Gi0/0.50 instead.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
