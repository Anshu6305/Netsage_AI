# Topology — PT-DHCP-001

**Category:** DHCP · **Severity:** Critical · **Difficulty:** easy · **OSI layer:** Layer 7

## Description

Router0 (Cisco 1841) FastEthernet0/0 is 192.168.10.1/255.255.255.0 and acts as both default gateway and DHCP server for the segment. PC0 -> Switch0 (copper straight-through) -> Router0 Fa0/0 (copper straight-through) There is no separate DHCP server and no relay in this topology.

## Reconstructed initial configuration

> Reconstructed from the topology note above, not captured from a device.
> Adjust interface numbering to match the hardware you build it on, and add
> anything the note leaves implicit before you inject the fault.

```
! --- R1 ---
enable
configure terminal
interface FastEthernet0/0
 ip address 192.168.10.1 255.255.255.128
 no shutdown
!
end
```
