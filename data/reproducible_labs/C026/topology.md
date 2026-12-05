# Topology — C026

**Category:** NAT · **Severity:** Medium · **Difficulty:** hard · **OSI layer:** Layer 3

## Description

R1 performs NAT overload for the inside VLANs. ACL 1 selects which inside networks are translated: VLAN 10 (192.168.10.0/24) and VLAN 30 (192.168.30.0/24), each needing wildcard 0.0.0.255.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 10
vlan 30
end
```
