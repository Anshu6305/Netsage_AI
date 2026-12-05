# Expected result — C015

## Expected diagnosis

The A record for intranet.corp.local still points to the retired address 192.168.99.2 instead of the current server at 192.168.99.20. Fix: update the host entry/A record to 192.168.99.20.

- **OSI layer:** Layer 7
- **Severity:** Low
- **Concept:** Wrong A record / typo in DNS zone

## Next diagnostic command

```
show hosts (on DNS-SRV, to confirm the stored A record)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On the DNS server, correct the A record for intranet.corp.local from 192.168.99.2 to 192.168.99.20 (the live intranet server).

## Verification

```
PC-H> nslookup intranet.corp.local
```

**A successful fix looks like:** The lookup returns 192.168.99.20 and the site loads.
