# Expected result — C010

## Expected diagnosis

The DHCP pool's network statement (192.168.13.0/24) was typo'd and does not match VLAN 30's actual subnet (192.168.30.0/24). Fix: `network 192.168.30.0 255.255.255.0` and matching `default-router 192.168.30.1` in pool VLAN30-POOL.

- **OSI layer:** Layer 7
- **Severity:** Medium
- **Concept:** DHCP pool network mismatch

## Next diagnostic command

```
show running-config | section ip dhcp pool VLAN30-POOL
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `ip dhcp pool VLAN30-POOL` -> `network 192.168.30.0 255.255.255.0` -> `default-router 192.168.30.1`. Then have PC-F release and renew.

## Verification

```
show ip dhcp binding
```

**A successful fix looks like:** Bindings are issued from 192.168.30.0/24 and PC-F's gateway is on its own subnet.
