# Fault injection — C032

**Fault:** Guest SSID not isolated from internal VLAN

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

A guest laptop on 'GuestWiFi' successfully reaches and browses the internal file server (192.168.99.15) -- a security exposure flagged during a routine check, not a user complaint.

## What the fault actually is

ACL 150 exists and correctly denies guest-to-internal traffic, but it was never applied to Gi0/0.50 (`ip access-group 150 in` is missing), so guest traffic is not filtered at all. Fix: apply `ip access-group 150 in` on Gi0/0.50.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
