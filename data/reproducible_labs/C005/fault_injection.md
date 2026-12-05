# Fault injection — C005

**Fault:** Wrong default gateway on host

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-C can ping/reach other VLAN 10 hosts but cannot reach any off-subnet address, including the default gateway itself.

## What the fault actually is

PC-C's default gateway (192.168.10.254) does not match the router's actual VLAN 10 interface address (192.168.10.1). Fix: correct the PC's default gateway to 192.168.10.1.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
