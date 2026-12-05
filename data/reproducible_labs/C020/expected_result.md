# Expected result — C020

## Expected diagnosis

`passive-interface Serial0/0/0` was applied to the WAN link instead of the LAN interface, so OSPF hellos never leave Serial0/0/0 and the R1-R2 adjacency cannot form. Fix: remove `passive-interface Serial0/0/0` and instead apply `passive-interface GigabitEthernet0/0.20` on the LAN-only interface.

- **OSI layer:** Layer 3
- **Severity:** Low
- **Concept:** Passive-interface suppressing updates

## Next diagnostic command

```
show ip ospf interface brief
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `router ospf 1` -> `no passive-interface Serial0/0/0` -> `passive-interface GigabitEthernet0/0.20`. The LAN edge should be passive; the WAN link must not be.

## Verification

```
show ip ospf neighbor  then  show ip route (on R2)
```

**A successful fix looks like:** R1 and R2 reach FULL adjacency and R2 lists 192.168.20.0/24 as an 'O' route.
