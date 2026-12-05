# Topology — C032

**Category:** Wireless · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 3/4

## Description

GuestWiFi (VLAN 50, 192.168.50.0/24) should be isolated by ACL 150 from reaching internal subnets, including the file server on VLAN 99.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 50
vlan 99
end
```
