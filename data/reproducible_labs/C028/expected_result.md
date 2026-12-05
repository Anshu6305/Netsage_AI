# Expected result — C028

## Expected diagnosis

The NAT overload statement points at Serial0/2/0, which is administratively down and has no IP, instead of the active Serial0/1/0 link. Fix: `ip nat inside source list 1 interface Serial0/1/0 overload`.

- **OSI layer:** Layer 3
- **Severity:** Low
- **Concept:** NAT overload rule references wrong outside interface

## Next diagnostic command

```
show ip interface brief
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Point the overload rule at the interface that is actually up and carrying the default route: `ip nat inside source list 1 interface Serial0/1/0 overload`, and remove the stale statement.

## Verification

```
show ip nat translations
```

**A successful fix looks like:** Inside hosts appear translated behind the Serial0/1/0 address.
