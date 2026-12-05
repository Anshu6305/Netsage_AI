# Expected result — C002

## Expected diagnosis

VLAN 30 is missing from the trunk's allowed-VLAN list on Gi0/1, so VLAN 30 traffic is pruned at the trunk. Fix: `switchport trunk allowed vlan add 30` on the Gi0/1 trunk port(s).

- **OSI layer:** Layer 2
- **Severity:** Medium
- **Concept:** VLAN not allowed on trunk

## Next diagnostic command

```
show interfaces trunk (on SW2's side of the same link)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On SW1 Gi0/1 (and the matching port on SW2): `switchport trunk allowed vlan add 30`.

## Verification

```
show interfaces trunk
```

**A successful fix looks like:** Gi0/1's 'Vlans allowed on trunk' list reads 1,10,20,30 and VLAN 30 also appears under 'Vlans allowed and active in management domain'.
