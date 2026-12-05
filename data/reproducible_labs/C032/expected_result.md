# Expected result — C032

## Expected diagnosis

ACL 150 exists and correctly denies guest-to-internal traffic, but it was never applied to Gi0/0.50 (`ip access-group 150 in` is missing), so guest traffic is not filtered at all. Fix: apply `ip access-group 150 in` on Gi0/0.50.

- **OSI layer:** Layer 3/4
- **Severity:** Medium
- **Concept:** Guest SSID not isolated from internal VLAN

## Next diagnostic command

```
show access-lists 150
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `interface gigabitethernet0/0.50` -> `ip access-group 150 in`. The ACL itself is already correct.

## Verification

```
show ip interface gi0/0.50
```

**A successful fix looks like:** 'Inbound access list is 150' and a guest client can no longer reach 192.168.99.0/24 while internet access still works.
