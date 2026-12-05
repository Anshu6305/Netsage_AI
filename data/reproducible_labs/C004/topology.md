# Topology — C004

**Category:** VLAN · **Severity:** Low · **Difficulty:** moderate · **OSI layer:** Layer 2

## Description

Trunk link between SW1 Gi0/2 and SW3 Gi0/1 carries VLANs 1,10,20,30.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- SW1 ---
enable
configure terminal
interface Gi0/2
 switchport mode trunk
 switchport trunk encapsulation dot1q
!
end
```
