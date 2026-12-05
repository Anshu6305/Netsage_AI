# Expected result — C014

## Expected diagnosis

ACL 120 permits HTTP/HTTPS/ICMP but has no permit entry for DNS (UDP/TCP 53), so DNS queries hit the implicit/explicit deny. Fix: add `permit udp any any eq 53` (and `permit tcp any any eq 53`) to ACL 120.

- **OSI layer:** Layer 3/4
- **Severity:** Medium
- **Concept:** ACL blocking DNS (port 53)

## Next diagnostic command

```
show ip interface gi0/0.20 (confirm which direction ACL 120 is applied)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `ip access-list extended 120` -> insert `permit udp 192.168.20.0 0.0.0.255 host 192.168.99.10 eq 53` (and the tcp/53 equivalent) ahead of the implicit deny.

## Verification

```
show access-lists 120
```

**A successful fix looks like:** The DNS permit entry is present with a rising match counter, and VLAN 20 clients resolve names.
