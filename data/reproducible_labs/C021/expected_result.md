# Expected result — C021

## Expected diagnosis

ACL 101 permits HTTP and ICMP to the file server but has no rule allowing TCP 445 (SMB), so SMB traffic hits the implicit/explicit deny at the end. Fix: add `permit tcp any host 192.168.99.15 eq 445` above the deny line.

- **OSI layer:** Layer 3/4
- **Severity:** Medium
- **Concept:** Missing permit entry (implicit deny)

## Next diagnostic command

```
show ip interface gi0/0.10 (confirm where ACL 101 is applied)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Add the missing permit ahead of the implicit deny, e.g. `ip access-list extended 101` -> `permit tcp 192.168.10.0 0.0.0.255 host 192.168.99.15 eq 445`.

## Verification

```
show access-lists 101
```

**A successful fix looks like:** The new entry is present and its match counter increments as clients connect.
