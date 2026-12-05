# Expected result — C011

## Expected diagnosis

Gi0/0.40 has no `ip helper-address 192.168.99.10`, so broadcast DHCP DISCOVER packets from VLAN 40 are never relayed to the DHCP server. Fix: add `ip helper-address 192.168.99.10` to Gi0/0.40.

- **OSI layer:** Layer 3
- **Severity:** High
- **Concept:** Missing ip helper-address for relayed DHCP

## Next diagnostic command

```
show ip dhcp server statistics
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `interface gigabitethernet0/0.40` -> `ip helper-address 192.168.99.10`.

## Verification

```
show ip dhcp binding
```

**A successful fix looks like:** A VLAN 40 client appears in the binding table with a 192.168.40.0/24 address after a DHCP renew.
