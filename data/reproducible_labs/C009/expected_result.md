# Expected result — C009

## Expected diagnosis

The pool's network is configured as a /27 (255.255.255.224, 30 usable) but VLAN 20 has more than 30 hosts, so the pool is fully leased out. Fix: widen the pool network to 255.255.255.0 (/24) to match the intended VLAN 20 subnet size.

- **OSI layer:** Layer 7
- **Severity:** High
- **Concept:** DHCP pool exhausted

## Next diagnostic command

```
show ip dhcp conflict
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `ip dhcp pool VLAN20-POOL` -> `network 192.168.20.0 255.255.255.0`, keeping `ip dhcp excluded-address 192.168.20.1 192.168.20.9` so statics stay protected.

## Verification

```
show ip dhcp pool VLAN20-POOL
```

**A successful fix looks like:** 'Total addresses' rises to 254 and 'Leased addresses' is well below it; new clients lease successfully.
