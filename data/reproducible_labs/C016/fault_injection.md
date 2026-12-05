# Fault injection — C016

**Fault:** Stale static DNS on client

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-I cannot resolve any internal or external hostnames; other DHCP-assigned PCs on the same VLAN resolve names fine.

## What the fault actually is

PC-I is statically pointed at the old, decommissioned DNS server (192.168.99.5) instead of the current one (192.168.99.10). Fix: update PC-I's static DNS setting to 192.168.99.10 (or switch it to DHCP).

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
