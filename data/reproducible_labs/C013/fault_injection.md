# Fault injection — C013

**Fault:** Wrong DNS server pushed via DHCP

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-G can ping 192.168.99.10 and any IP address directly, but `ping fileserver.corp.local` and browsing by hostname fail with 'Pinging ... could not find host'.

## What the fault actually is

The pool hands out 8.8.8.8 (public DNS, unreachable from this isolated lab topology) instead of the internal DNS server 192.168.99.10, so internal-zone names can't resolve. Fix: `dns-server 192.168.99.10` in pool VLAN10-POOL.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
