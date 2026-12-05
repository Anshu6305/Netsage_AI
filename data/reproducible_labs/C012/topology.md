# Topology — C012

**Category:** DHCP · **Severity:** Critical · **Difficulty:** easy · **OSI layer:** Layer 7

## Description

R1 is configured as the DHCP server for VLAN 10/20/30 pools.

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
