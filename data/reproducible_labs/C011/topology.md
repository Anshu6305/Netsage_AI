# Topology — C011

**Category:** DHCP · **Severity:** High · **Difficulty:** moderate · **OSI layer:** Layer 3

## Description

DHCP server sits in VLAN 99 (192.168.99.10); clients in VLAN 40 must have requests relayed by R1 Gi0/0.40.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 40
vlan 99
end
```
