# Topology — C013

**Category:** DNS · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 7

## Description

DHCP pool VLAN10-POOL should hand out dns-server 192.168.99.10 (internal DNS).

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 10
end
```
