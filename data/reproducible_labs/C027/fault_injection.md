# Fault injection — C027

**Fault:** Static NAT port conflict

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

External users reach the web server fine on port 80, but requests intended for the second app never arrive; the app owner reports total outage from outside.

## What the fault actually is

Two static NAT entries both map to the same outside address/port (203.0.113.1:80); the second entry can't coexist and effectively shadows/conflicts with the first. Fix: use a distinct outside port for the second app, e.g. `ip nat inside source static tcp 192.168.99.30 80 203.0.113.1 8080`.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
