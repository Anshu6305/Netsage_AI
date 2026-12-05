# Expected result — C005

## Expected diagnosis

PC-C's default gateway (192.168.10.254) does not match the router's actual VLAN 10 interface address (192.168.10.1). Fix: correct the PC's default gateway to 192.168.10.1.

- **OSI layer:** Layer 3
- **Severity:** High
- **Concept:** Wrong default gateway on host

## Next diagnostic command

```
show ip interface brief (on R1, to confirm the real VLAN 10 gateway address)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On PC-C, change the default gateway from 192.168.10.254 to 192.168.10.1. No router-side change is required -- R1's Gi0/0.10 is already correct.

## Verification

```
PC-C> ping 192.168.10.1  then  PC-C> ping 192.168.20.10
```

**A successful fix looks like:** Both pings reply. `show ip` on PC-C reports 'Default Gateway: 192.168.10.1'.
