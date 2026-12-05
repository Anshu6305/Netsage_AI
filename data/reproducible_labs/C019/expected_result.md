# Expected result — C019

## Expected diagnosis

The static route's next-hop (10.0.0.6) is not a live address on the 10.0.0.0/30 WAN link (R2's real WAN IP is 10.0.0.2), so the next hop never resolves. Fix: `ip route 172.16.5.0 255.255.255.0 10.0.0.2` (correct next hop, or replace `no ip route ...10.0.0.6`).

- **OSI layer:** Layer 3
- **Severity:** Medium
- **Concept:** Wrong next-hop on static route

## Next diagnostic command

```
show ip route 10.0.0.6 (check whether the next hop is even reachable)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On R1: `no ip route 172.16.5.0 255.255.255.0 10.0.0.6` then `ip route 172.16.5.0 255.255.255.0 10.0.0.2`.

## Verification

```
show ip route static  then  ping a host in 172.16.5.0/24
```

**A successful fix looks like:** The static route reads 'via 10.0.0.2' and end-to-end pings succeed.
