# Expected result — C004

## Expected diagnosis

Native VLAN mismatch: SW1 Gi0/2 uses native VLAN 1 while SW3 Gi0/1 uses native VLAN 99. Fix: set matching native VLAN on both ends with `switchport trunk native vlan <id>`.

- **OSI layer:** Layer 2
- **Severity:** Low
- **Concept:** Native VLAN mismatch on trunk

## Next diagnostic command

```
show interfaces gi0/2 switchport (confirm the configured native VLAN on each end)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Agree one native VLAN for the link. On SW1: `interface gi0/2` -> `switchport trunk native vlan 99` (or set SW3's Gi0/1 back to 1). Both ends must match.

## Verification

```
show interfaces trunk
```

**A successful fix looks like:** Both switches report the same Native vlan value and the %CDP-4-NATIVE_VLAN_MISMATCH log messages stop.
