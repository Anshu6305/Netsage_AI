# Topology — C002

**Category:** VLAN · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 2

## Description

SW1 (VLAN 30 hosts) trunks to SW2 via Gi0/1. SW2 hosts VLAN 30 server 192.168.30.5.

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

! --- SW1 ---
enable
configure terminal
interface Gi0/1
 switchport mode trunk
 switchport trunk encapsulation dot1q
!
end
```
