# Fault injection — C007

**Fault:** Duplicate gateway IP

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

VLAN 30 hosts see intermittent gateway reachability; some pings to .1 succeed, others fail or return replies from an unexpected MAC address.

## What the fault actually is

IP address conflict: a server NIC is statically configured with 192.168.30.1, duplicating R1's gateway address. Fix: remove the static IP from the server (or reassign it) so only R1's Gi0/0.30 owns 192.168.30.1.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
