# Expected result — C025

## Expected diagnosis

Neither `ip nat inside` (on the LAN subinterfaces) nor `ip nat outside` (on Serial0/1/0) has been applied, so NAT never triggers despite the translation rule existing. Fix: add `ip nat inside` to each VLAN subinterface and `ip nat outside` to Serial0/1/0.

- **OSI layer:** Layer 3
- **Severity:** High
- **Concept:** Missing inside/outside interface designation

## Next diagnostic command

```
show ip nat statistics
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Mark the interfaces: on the LAN subinterface `ip nat inside`, on the WAN interface `ip nat outside`. Without both, NAT never engages.

## Verification

```
show ip nat translations
```

**A successful fix looks like:** Translation entries appear for inside hosts and outbound connectivity works.
