# Topology — C020

**Category:** Routing · **Severity:** Low · **Difficulty:** hard · **OSI layer:** Layer 3

## Description

R1 runs OSPF; Gi0/0.20 (VLAN 20 LAN) should stay passive but the WAN Serial0/0/0 link to R2 must actively exchange hellos.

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
