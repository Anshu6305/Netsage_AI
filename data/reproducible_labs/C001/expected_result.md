# Expected result — C001

## Expected diagnosis

VLAN 20 does not exist in the switch's VLAN database, so Fa0/5 (assigned to VLAN 20) is operationally inactive. Fix: create VLAN 20 with `vlan 20` / `name <name>` in config mode.

- **OSI layer:** Layer 2
- **Severity:** High
- **Concept:** VLAN not created on switch

## Next diagnostic command

```
show running-config | section vlan
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On SW1: `configure terminal` -> `vlan 20` -> `name MARKETING` -> `end`. Creating the VLAN in the database brings the already-configured access port Fa0/5 out of its inactive state.

## Verification

```
show vlan brief
```

**A successful fix looks like:** VLAN 20 is listed as active and Fa0/5 appears in its port list; `show interfaces fa0/5 switchport` no longer reports 'Access Mode VLAN: 20 (Inactive)'.
