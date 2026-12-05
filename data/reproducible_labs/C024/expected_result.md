# Expected result — C024

## Expected diagnosis

ACL 104 was applied inbound on Gi0/0.10 (the HR/VLAN 10 interface) instead of Gi0/0.50 (the guest VLAN interface it was written for), so it filters the wrong population. Fix: remove `ip access-group 104 in` from Gi0/0.10 and apply it on Gi0/0.50 instead.

- **OSI layer:** Layer 3/4
- **Severity:** Medium
- **Concept:** ACL applied to wrong interface

## Next diagnostic command

```
show ip interface brief | include Gigabit
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Remove the ACL from the interface it was applied to in error and apply it to the intended interface with `ip access-group <acl> in`.

## Verification

```
show ip interface <intended-interface>
```

**A successful fix looks like:** The ACL is listed on the intended interface only, and the unintended blocking stops.
