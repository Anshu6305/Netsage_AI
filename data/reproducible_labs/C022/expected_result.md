# Expected result — C022

## Expected diagnosis

ACL 102 is applied `in` on Gi0/0.30 instead of `out`. Applied inbound it filters traffic VLAN 30 clients are sending, and a client's opening TCP SYN has no ACK bit set, so it does not match `established` and is dropped by the implicit deny - no session can ever start. The zero match count on entry 10 confirms nothing is getting through. Fix: remove `ip access-group 102 in` and apply `ip access-group 102 out` on Gi0/0.30.

- **OSI layer:** Layer 3/4
- **Severity:** Medium
- **Concept:** ACL applied in wrong direction

## Next diagnostic command

```
show ip interface gi0/0.30
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Re-apply the ACL in the correct direction: on Gi0/0.30, `no ip access-group 102 in` then `ip access-group 102 out`. The ACL itself needs no change.

## Verification

```
show ip interface gi0/0.30
```

**A successful fix looks like:** 'Outgoing access list is 102' with 'Inbound access list is not set', and VLAN 30 clients can open new sessions again while unsolicited inbound connections are still dropped.
