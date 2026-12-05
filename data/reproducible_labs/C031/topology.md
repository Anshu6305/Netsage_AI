# Topology — C031

**Category:** Wireless · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 2

## Description

SSID 'CorpWiFi' should map to VLAN 10 (staff) via the AP's dot11 association; SSID 'GuestWiFi' should map to VLAN 50 (guest).

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 10
vlan 50
end
```
