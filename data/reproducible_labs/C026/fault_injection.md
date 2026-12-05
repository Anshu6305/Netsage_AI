# Fault injection — C026

**Fault:** NAT ACL wildcard mask typo

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Hosts in VLAN 10 (192.168.10.0/24) reach the internet fine; hosts in VLAN 30 (192.168.30.0/24) cannot reach anything outside, and no translations appear for them.

## What the fault actually is

Entry 20 of ACL 1 carries wildcard 0.0.0.0 instead of 0.0.0.255. A 0.0.0.0 wildcard is an exact-host match, so it matches only the network address 192.168.30.0 itself and no real host in VLAN 30. Their traffic is never selected for translation, which is why the entry shows 0 matches and no VLAN 30 entries appear in the translation table. Fix: `no 20` then `20 permit 192.168.30.0 0.0.0.255` under `ip access-list standard 1`.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
