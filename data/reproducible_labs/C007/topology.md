# Topology — C007

**Category:** Gateway · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 3

## Description

R1 Gi0/0.30 should be the sole 192.168.30.1 device (VLAN 30 gateway). A misconfigured server NIC was also statically set to 192.168.30.1.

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
