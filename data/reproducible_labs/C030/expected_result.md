# Expected result — C030

## Expected diagnosis

The AP's SSID is hidden (`no guest-mode`) and Laptop-B's manually-entered profile name "CorpWifi_5G" does not exactly match the real SSID "CorpWiFi-5G" (case and hyphen/underscore differ), so it never matches a hidden network. Fix: correct Laptop-B's saved SSID to exactly "CorpWiFi-5G".

- **OSI layer:** Layer 1/2
- **Severity:** Low
- **Concept:** SSID mismatch with hidden network

## Next diagnostic command

```
show dot11 associations  (and re-read the AP's configured SSID string exactly)
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Correct Laptop-B's manually entered SSID to exactly 'CorpWiFi-5G'. Leave the SSID hidden -- `no guest-mode` is the intended design here, not the fault.

## Verification

```
show dot11 associations
```

**A successful fix looks like:** Laptop-B associates to CorpWiFi-5G while the SSID remains non-broadcast.
