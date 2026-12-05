# Fault injection — C009

**Fault:** DHCP pool exhausted

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

New PCs joining VLAN 20 fail to obtain an IP address (stuck on Automatic Private IP / 'DHCP request failed'); existing leased PCs are unaffected.

## What the fault actually is

The pool's network is configured as a /27 (255.255.255.224, 30 usable) but VLAN 20 has more than 30 hosts, so the pool is fully leased out. Fix: widen the pool network to 255.255.255.0 (/24) to match the intended VLAN 20 subnet size.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
