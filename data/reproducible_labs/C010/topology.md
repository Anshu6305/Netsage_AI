# Topology — C010

**Category:** DHCP · **Severity:** Medium · **Difficulty:** easy · **OSI layer:** Layer 7

## Description

VLAN 30 hosts (192.168.30.0/24) should lease from pool VLAN30-POOL.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 30
end
```
