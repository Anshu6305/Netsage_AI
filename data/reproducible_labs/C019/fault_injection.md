# Fault injection — C019

**Fault:** Wrong next-hop on static route

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Traffic to 172.16.5.0/24 is black-holed; `show ip route` lists the route but pings fail and the route ages without ARP resolution.

## What the fault actually is

The static route's next-hop (10.0.0.6) is not a live address on the 10.0.0.0/30 WAN link (R2's real WAN IP is 10.0.0.2), so the next hop never resolves. Fix: `ip route 172.16.5.0 255.255.255.0 10.0.0.2` (correct next hop, or replace `no ip route ...10.0.0.6`).

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
