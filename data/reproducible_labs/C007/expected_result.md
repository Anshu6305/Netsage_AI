# Expected result — C007

## Expected diagnosis

IP address conflict: a server NIC is statically configured with 192.168.30.1, duplicating R1's gateway address. Fix: remove the static IP from the server (or reassign it) so only R1's Gi0/0.30 owns 192.168.30.1.

- **OSI layer:** Layer 3
- **Severity:** Medium
- **Concept:** Duplicate gateway IP

## Next diagnostic command

```
show mac address-table address 001a.2b3c.4d5e (locate the offending port)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Trace MAC 001a.2b3c.4d5e to its switch port, then reassign that server's NIC to an unused address in 192.168.30.0/24. Do not change R1 -- the router is the legitimate owner of 192.168.30.1.

## Verification

```
show arp | include 192.168.30.1
```

**A successful fix looks like:** Exactly one MAC (R1's 00E0.F7B2.0A01) answers for 192.168.30.1, and PC-D's arp -a shows a single stable entry.
