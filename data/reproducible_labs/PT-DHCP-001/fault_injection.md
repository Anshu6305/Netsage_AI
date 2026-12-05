# Fault injection — PT-DHCP-001

**Fault:** DHCP service globally disabled

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC0 Desktop > IP Configuration > DHCP returns 'DHCP request failed.' and no address is assigned.

## What the fault actually is

DHCP service is globally disabled on the router (`no service dhcp`), so the router will not answer DHCP DISCOVER even though the pool TESTPOOL is present and correctly configured.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
