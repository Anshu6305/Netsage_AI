# Topology — C022

**Category:** ACL · **Severity:** Medium · **Difficulty:** moderate · **OSI layer:** Layer 3/4

## Description

R1 Gi0/0.30 is the VLAN 30 gateway. ACL 102 (`permit tcp any any established`) is meant to be applied OUTBOUND on Gi0/0.30, so that only return traffic for sessions VLAN 30 clients started is allowed back in, and unsolicited inbound connections are dropped.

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
