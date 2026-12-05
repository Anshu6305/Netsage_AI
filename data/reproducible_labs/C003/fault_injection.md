# Fault injection — C003

**Fault:** Access port assigned wrong VLAN

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-B receives an IP address via DHCP but it is on the 192.168.10.0/24 (VLAN 10) range instead of 192.168.20.0/24, and cannot reach Marketing file share.

## What the fault actually is

Fa0/8 is statically assigned to VLAN 10 instead of VLAN 20. Fix: `switchport access vlan 20` on Fa0/8.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
