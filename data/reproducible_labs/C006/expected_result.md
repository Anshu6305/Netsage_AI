# Expected result — C006

## Expected diagnosis

Subinterface Gi0/0.10 (the VLAN 10 gateway) is administratively shut down. Fix: `no shutdown` on Gi0/0.10.

- **OSI layer:** Layer 3
- **Severity:** Critical
- **Concept:** Gateway subinterface down

## Next diagnostic command

```
show running-config interface gi0/0.10
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `interface gigabitethernet0/0.10` -> `no shutdown`.

## Verification

```
show ip interface brief
```

**A successful fix looks like:** GigabitEthernet0/0.10 shows status 'up' and protocol 'up'; VLAN 10 hosts can reach 192.168.10.1 again.
