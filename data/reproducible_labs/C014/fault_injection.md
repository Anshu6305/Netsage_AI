# Fault injection — C014

**Fault:** ACL blocking DNS (port 53)

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

PC-H can ping the DNS server IP directly but every `nslookup`/hostname lookup times out.

## What the fault actually is

ACL 120 permits HTTP/HTTPS/ICMP but has no permit entry for DNS (UDP/TCP 53), so DNS queries hit the implicit/explicit deny. Fix: add `permit udp any any eq 53` (and `permit tcp any any eq 53`) to ACL 120.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
