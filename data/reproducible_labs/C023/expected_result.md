# Expected result — C023

## Expected diagnosis

A blanket `deny ip any any` sits at sequence 10, above the rules that express the actual policy. ACLs are evaluated top-down and stop at the first match, so entry 10 drops every packet and entries 20 and 30 are never reached - their zero match counters prove it. The entries themselves are correct; their order is not. Fix: remove the stray blanket deny with `no 10` under `ip access-list extended 103`, leaving deny-Telnet then permit-everything-else.

- **OSI layer:** Layer 3/4
- **Severity:** Low
- **Concept:** ACL statement ordering blocks intended traffic

## Next diagnostic command

```
show access-lists 103 (read the entries in sequence order)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Remove the stray blanket deny that shadows the real policy: `ip access-list extended 103` -> `no 10`. That leaves `deny tcp any any eq 23` followed by `permit ip any any`, which is the intended order.

## Verification

```
show access-lists 103
```

**A successful fix looks like:** Entry 10 is gone; the deny-Telnet and permit-everything-else entries now show rising match counters, and guest devices reach the internet while Telnet stays blocked.
