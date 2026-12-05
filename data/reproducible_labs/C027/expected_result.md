# Expected result — C027

## Expected diagnosis

Two static NAT entries both map to the same outside address/port (203.0.113.1:80); the second entry can't coexist and effectively shadows/conflicts with the first. Fix: use a distinct outside port for the second app, e.g. `ip nat inside source static tcp 192.168.99.30 80 203.0.113.1 8080`.

- **OSI layer:** Layer 3/4
- **Severity:** Medium
- **Concept:** Static NAT port conflict

## Next diagnostic command

```
show ip nat translations | include 80
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Remove the conflicting static NAT entry and re-map the second server to a different outside port (or a different outside address).

## Verification

```
show ip nat translations
```

**A successful fix looks like:** Each inside server has its own unambiguous outside address/port pair.
