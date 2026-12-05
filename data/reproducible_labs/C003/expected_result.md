# Expected result — C003

## Expected diagnosis

Fa0/8 is statically assigned to VLAN 10 instead of VLAN 20. Fix: `switchport access vlan 20` on Fa0/8.

- **OSI layer:** Layer 2
- **Severity:** Medium
- **Concept:** Access port assigned wrong VLAN

## Next diagnostic command

```
show mac address-table interface fa0/8
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On SW1: `interface fa0/8` -> `switchport access vlan 20`. Then release/renew PC-B's DHCP lease so it picks up a VLAN 20 address.

## Verification

```
show interfaces fa0/8 switchport
```

**A successful fix looks like:** 'Access Mode VLAN: 20 (MARKETING)' and PC-B's next lease comes from 192.168.20.0/24.
