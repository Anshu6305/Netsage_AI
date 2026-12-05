# Expected result — C017

## Expected diagnosis

R1 has no route (static or dynamic) to 203.0.113.0/24, so return traffic from R2's LAN is dropped at R1. Fix: `ip route 203.0.113.0 255.255.255.0 10.0.0.2` on R1 (or enable a routing protocol).

- **OSI layer:** Layer 3
- **Severity:** High
- **Concept:** Missing static route

## Next diagnostic command

```
show ip route 203.0.113.0
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `ip route 203.0.113.0 255.255.255.0 10.0.0.2` (or advertise the network in the IGP if one is in use).

## Verification

```
show ip route
```

**A successful fix looks like:** An 'S 203.0.113.0/24 [1/0] via 10.0.0.2' entry appears and VLAN hosts can reach R2's LAN.
