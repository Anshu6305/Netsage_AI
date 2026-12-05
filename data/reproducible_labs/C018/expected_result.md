# Expected result — C018

## Expected diagnosis

R1 advertises the WAN link in OSPF area 0 while R2 advertises the same link in area 1 -- area mismatch prevents the neighbor adjacency from forming. Fix: configure both routers' `network 10.0.0.0 0.0.0.3` statement under the same area (area 0).

- **OSI layer:** Layer 3
- **Severity:** Medium
- **Concept:** OSPF neighbor down - network statement mismatch

## Next diagnostic command

```
show ip ospf interface serial0/0/0
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R2: `router ospf 1` -> `no network 10.0.0.0 0.0.0.3 area 1` -> `network 10.0.0.0 0.0.0.3 area 0`. Both ends of a link must be in the same area.

## Verification

```
show ip ospf neighbor
```

**A successful fix looks like:** R2 appears in FULL/DR or FULL/BDR state and 203.0.113.0/24 shows as an 'O' route in `show ip route` on R1.
