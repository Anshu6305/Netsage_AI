# Expected result — C031

## Expected diagnosis

The 'CorpWiFi' SSID is bound to VLAN 50 (guest) instead of VLAN 10 (staff). Fix: change the CorpWiFi SSID's VLAN binding to `vlan 10` on Dot11Radio0.

- **OSI layer:** Layer 2
- **Severity:** Medium
- **Concept:** SSID mapped to wrong VLAN

## Next diagnostic command

```
show running-config interface Dot11Radio0
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

On the AP: `interface Dot11Radio0` -> `ssid CorpWiFi` -> `vlan 10`.

## Verification

```
show dot11 associations  then check a staff client's address
```

**A successful fix looks like:** Staff clients on CorpWiFi receive 192.168.10.0/24 addresses and reach staff shares.
