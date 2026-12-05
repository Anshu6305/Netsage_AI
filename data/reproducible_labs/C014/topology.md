# Topology — C014

**Category:** DNS · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 3/4

## Description

DNS server 192.168.99.10 is reachable at Layer 3; VLAN 20 client traffic is filtered by ACL 120 applied inbound on R1 Gi0/0.20.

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
