# Expected result — C016

## Expected diagnosis

PC-I is statically pointed at the old, decommissioned DNS server (192.168.99.5) instead of the current one (192.168.99.10). Fix: update PC-I's static DNS setting to 192.168.99.10 (or switch it to DHCP).

- **OSI layer:** Layer 7
- **Severity:** Low
- **Concept:** Stale static DNS on client

## Next diagnostic command

```
show ip (on a working DHCP client, to read the correct DNS server address)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On PC-I, change the static DNS server from 192.168.99.5 to 192.168.99.10 -- or switch the host to DHCP so it tracks future migrations automatically.

## Verification

```
PC-I> nslookup fileserver.corp.local
```

**A successful fix looks like:** The lookup succeeds and returns 192.168.99.15.
