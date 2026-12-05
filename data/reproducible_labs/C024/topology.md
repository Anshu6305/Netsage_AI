# Topology — C024

**Category:** ACL · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 3/4

## Description

ACL 104 (deny guest VLAN 50 from reaching 192.168.10.0/24 HR subnet) was intended for Gi0/0.50 (guest VLAN interface).

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 50
end
```
