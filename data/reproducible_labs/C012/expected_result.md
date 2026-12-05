# Expected result — C012

## Expected diagnosis

DHCP service is globally disabled on R1 (`no service dhcp`). Fix: enable it with `service dhcp` in global configuration mode.

- **OSI layer:** Layer 7
- **Severity:** Critical
- **Concept:** DHCP service disabled

## Next diagnostic command

```
show ip dhcp pool
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `configure terminal` -> `service dhcp`.

## Verification

```
show ip dhcp binding
```

**A successful fix looks like:** Clients start appearing in the binding table again; `show running-config | include dhcp` no longer shows `no service dhcp`.
