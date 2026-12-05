# Fault injection — C008

**Fault:** Gateway on wrong subnet (mask mismatch)

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-E cannot reach the gateway or any off-subnet host; local VLAN 40 hosts also unreachable.

## What the fault actually is

Subnet mask 255.255.255.192 (/26) puts 192.168.40.20 in the 192.168.40.0/26 block (usable .1-.62 belongs to a different logical segment than intended /24 design), placing the configured gateway and host on inconsistent addressing versus the rest of VLAN 40 which uses /24. Fix: correct PC-E's mask to 255.255.255.0 to match the VLAN 40 /24 design.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
