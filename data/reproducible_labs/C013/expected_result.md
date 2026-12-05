# Expected result — C013

## Expected diagnosis

The pool hands out 8.8.8.8 (public DNS, unreachable from this isolated lab topology) instead of the internal DNS server 192.168.99.10, so internal-zone names can't resolve. Fix: `dns-server 192.168.99.10` in pool VLAN10-POOL.

- **OSI layer:** Layer 7
- **Severity:** Medium
- **Concept:** Wrong DNS server pushed via DHCP

## Next diagnostic command

```
show running-config | section ip dhcp pool VLAN10-POOL
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `ip dhcp pool VLAN10-POOL` -> `dns-server 192.168.99.10`. The client needs no manual change -- it will pick the new server up on lease renewal.

## Verification

```
PC-G> ipconfig /renew  then  PC-G> nslookup fileserver.corp.local
```

**A successful fix looks like:** PC-G's DNS Server reads 192.168.99.10 and the lookup returns 192.168.99.15.
