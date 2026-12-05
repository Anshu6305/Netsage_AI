# Topology — C009

**Category:** DHCP · **Severity:** High · **Difficulty:** moderate · **OSI layer:** Layer 7

## Description

R1 DHCP pool VLAN20-POOL serves 192.168.20.0/24, network sized to only 30 addresses.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 20
end
```
