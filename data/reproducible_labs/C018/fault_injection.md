# Fault injection — C018

**Fault:** OSPF neighbor down - network statement mismatch

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

203.0.113.0/24 (R2 LAN) is missing from R1's routing table; direct WAN link ping to 10.0.0.2 succeeds.

## What the fault actually is

R1 advertises the WAN link in OSPF area 0 while R2 advertises the same link in area 1 -- area mismatch prevents the neighbor adjacency from forming. Fix: configure both routers' `network 10.0.0.0 0.0.0.3` statement under the same area (area 0).

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
