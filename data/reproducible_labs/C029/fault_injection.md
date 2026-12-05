# Fault injection — C029

**Fault:** Security/passphrase mismatch

Introduce exactly one fault into the working topology, then confirm the symptom below appears. Change nothing else — a lab with two faults teaches nothing about either.

## Expected symptom once the fault is in place

Laptop-A sees the 'CorpWiFi' SSID but repeatedly fails to associate ('incorrect password' / authentication failure); other laptops using the current passphrase connect fine.

## What the fault actually is

Laptop-A is using an outdated passphrase; the AP's configured WPA2-PSK key is 'N3tSage2026!', which no longer matches what was entered on the client. Fix: reconfigure Laptop-A's saved Wi-Fi profile with the current passphrase.

## Reversing it

Apply the fix in `expected_result.md` to return the lab to its working state.
