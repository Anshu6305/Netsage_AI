# Fault injection — C017

**Fault:** Missing static route

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

VLAN 10/20 hosts can reach R2's WAN interface (10.0.0.2) but not any host on R2's 203.0.113.0/24 LAN.

## What the fault actually is

R1 has no route (static or dynamic) to 203.0.113.0/24, so return traffic from R2's LAN is dropped at R1. Fix: `ip route 203.0.113.0 255.255.255.0 10.0.0.2` on R1 (or enable a routing protocol).

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
