# Topology — C001

**Category:** VLAN · **Severity:** High · **Difficulty:** easy · **OSI layer:** Layer 2

## Description

PC-A (VLAN 20, 192.168.20.10/24) connects to SW1 Fa0/5 (access, VLAN 20). SW1 uplinks to SW2/R1 via trunk Gi0/1.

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

! --- SW1 ---
enable
configure terminal
interface Fa0/5
 switchport mode access
 switchport access vlan 20
!
end

! --- R1 ---
enable
configure terminal
interface Gi0/1
 switchport mode trunk
 switchport trunk encapsulation dot1q
!
end

! --- End hosts (configure in the device's IP settings) ---
! PC-A: IP 192.168.20.10 / mask 255.255.255.0 / VLAN 20
```
