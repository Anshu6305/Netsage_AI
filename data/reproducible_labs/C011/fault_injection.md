# Fault injection — C011

**Fault:** Missing ip helper-address for relayed DHCP

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

All VLAN 40 clients fail to obtain a DHCP lease while VLAN 99 (local to server) works fine.

## What the fault actually is

Gi0/0.40 has no `ip helper-address 192.168.99.10`, so broadcast DHCP DISCOVER packets from VLAN 40 are never relayed to the DHCP server. Fix: add `ip helper-address 192.168.99.10` to Gi0/0.40.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
