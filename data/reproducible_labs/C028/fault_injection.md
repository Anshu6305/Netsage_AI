# Fault injection — C028

**Fault:** NAT overload rule references wrong outside interface

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Internal hosts get 'Destination host unreachable' for all internet traffic even though Serial0/1/0 shows up/up with a valid public IP.

## What the fault actually is

The NAT overload statement points at Serial0/2/0, which is administratively down and has no IP, instead of the active Serial0/1/0 link. Fix: `ip nat inside source list 1 interface Serial0/1/0 overload`.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
