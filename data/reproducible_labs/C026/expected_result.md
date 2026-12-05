# Expected result — C026

## Expected diagnosis

Entry 20 of ACL 1 carries wildcard 0.0.0.0 instead of 0.0.0.255. A 0.0.0.0 wildcard is an exact-host match, so it matches only the network address 192.168.30.0 itself and no real host in VLAN 30. Their traffic is never selected for translation, which is why the entry shows 0 matches and no VLAN 30 entries appear in the translation table. Fix: `no 20` then `20 permit 192.168.30.0 0.0.0.255` under `ip access-list standard 1`.

- **OSI layer:** Layer 3
- **Severity:** Medium
- **Concept:** NAT ACL wildcard mask typo

## Next diagnostic command

```
show access-lists 1
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Correct the wildcard on entry 20 so it covers the whole VLAN 30 subnet: `ip access-list standard 1` -> `no 20` -> `20 permit 192.168.30.0 0.0.0.255`.

## Verification

```
show access-lists 1  then  show ip nat translations
```

**A successful fix looks like:** Entry 20 reads wildcard 0.0.0.255 and its match counter rises; VLAN 30 hosts appear in the translation table alongside VLAN 10.
