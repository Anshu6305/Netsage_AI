# Fault injection — C022

**Fault:** ACL applied in wrong direction

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

VLAN 30 clients cannot reach anything outside their own subnet. Every new connection times out immediately, including plain web browsing, while hosts in other VLANs are unaffected.

## What the fault actually is

ACL 102 is applied `in` on Gi0/0.30 instead of `out`. Applied inbound it filters traffic VLAN 30 clients are sending, and a client's opening TCP SYN has no ACK bit set, so it does not match `established` and is dropped by the implicit deny - no session can ever start. The zero match count on entry 10 confirms nothing is getting through. Fix: remove `ip access-group 102 in` and apply `ip access-group 102 out` on Gi0/0.30.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
