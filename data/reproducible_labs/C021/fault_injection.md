# Fault injection — C021

**Fault:** Missing permit entry (implicit deny)

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

VLAN 10 hosts can browse the intranet web server (HTTP) but cannot connect to the file share; ping to the file server IP succeeds.

## What the fault actually is

ACL 101 permits HTTP and ICMP to the file server but has no rule allowing TCP 445 (SMB), so SMB traffic hits the implicit/explicit deny at the end. Fix: add `permit tcp any host 192.168.99.15 eq 445` above the deny line.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
