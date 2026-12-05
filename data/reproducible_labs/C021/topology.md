# Topology — C021

**Category:** ACL · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 3/4

## Description

ACL 101 on R1 Gi0/0.10 (inbound) should allow VLAN 10 to reach the file server on 192.168.99.15 over SMB (TCP 445).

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
```
