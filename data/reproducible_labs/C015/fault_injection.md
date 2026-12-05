# Fault injection — C015

**Fault:** Wrong A record / typo in DNS zone

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

`nslookup intranet.corp.local` succeeds but returns 192.168.99.2 (the old server's decommissioned address); browsing the site fails.

## What the fault actually is

The A record for intranet.corp.local still points to the retired address 192.168.99.2 instead of the current server at 192.168.99.20. Fix: update the host entry/A record to 192.168.99.20.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
