# Topology — C006

**Category:** Gateway · **Severity:** Critical · **Difficulty:** easy · **OSI layer:** Layer 3

## Description

R1 Gi0/0 is the router-on-a-stick trunk to SW1; Gi0/0.10 (VLAN10) = 192.168.10.1, Gi0/0.20 (VLAN20) = 192.168.20.1.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1: VLAN database ---
enable
configure terminal
vlan 10
vlan 20
end

! --- R1 ---
enable
configure terminal
interface Gi0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
 no shutdown
!
interface Gi0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
end
```
