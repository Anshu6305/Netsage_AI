# Expected result — C029

## Expected diagnosis

Laptop-A is using an outdated passphrase; the AP's configured WPA2-PSK key is 'N3tSage2026!', which no longer matches what was entered on the client. Fix: reconfigure Laptop-A's saved Wi-Fi profile with the current passphrase.

- **OSI layer:** Layer 1/2
- **Severity:** Medium
- **Concept:** Security/passphrase mismatch

## Next diagnostic command

```
show dot11 associations
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Update Laptop-A's saved Wi-Fi profile with the AP's current WPA2 passphrase. The AP configuration is correct and should not be changed.

## Verification

```
show dot11 associations
```

**A successful fix looks like:** Laptop-A's MAC appears in the association table and it receives an address on the SSID's VLAN.
