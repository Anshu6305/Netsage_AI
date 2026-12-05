# Topology — C005

**Category:** Gateway · **Severity:** High · **Difficulty:** easy · **OSI layer:** Layer 3

## Description

PC-C (192.168.10.15/24) on VLAN 10; R1 Gi0/0.10 is 192.168.10.1 (VLAN 10 gateway).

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

! --- R1 ---
enable
configure terminal
interface Gi0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
 no shutdown
!
end

! --- End hosts (configure in the device's IP settings) ---
! PC-C: IP 192.168.10.15 / mask 255.255.255.0
```
