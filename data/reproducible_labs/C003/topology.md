# Topology — C003

**Category:** VLAN · **Severity:** Medium · **Difficulty:** easy · **OSI layer:** Layer 2

## Description

PC-B should be in VLAN 20 (Marketing, 192.168.20.0/24) but is patched into SW1 Fa0/8.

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
