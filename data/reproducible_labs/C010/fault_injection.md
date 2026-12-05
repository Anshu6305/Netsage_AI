# Fault injection — C010

**Fault:** DHCP pool network mismatch

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-F on VLAN 30 receives an address in the 192.168.13.0/24 range, cannot reach anything on the local segment.

## What the fault actually is

The DHCP pool's network statement (192.168.13.0/24) was typo'd and does not match VLAN 30's actual subnet (192.168.30.0/24). Fix: `network 192.168.30.0 255.255.255.0` and matching `default-router 192.168.30.1` in pool VLAN30-POOL.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
