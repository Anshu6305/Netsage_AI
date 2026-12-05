# Reproducible lab specification — PT-DHCP-001

Standard eight-section format used by every case in this project. This one is
the reference example, because it is the only case where each section can be
checked against a screenshot of the real session.

| Field | Value |
| --- | --- |
| Case ID | `PT-DHCP-001` |
| Provenance | `verified_packet_tracer` |
| Category | DHCP |
| Severity | Critical |
| Difficulty | easy |
| OSI layer | Layer 7 |
| Concept | DHCP service globally disabled |
| Rebuild time | ~5 minutes in Packet Tracer |

## 1. Topology

| Device | Model | Interface | Configuration |
| --- | --- | --- | --- |
| Router0 | Cisco 1841 | Fa0/0 | 192.168.10.1 / 255.255.255.0, no shutdown |
| Switch0 | Cisco 2960-24TT | Fa0/1 | access VLAN 1 (default) |
| PC0 | PC-PT | Fa0 | DHCP |

Cabling: `PC0 → Switch0 → Router0 Fa0/0`, copper straight-through throughout.

## 2. Initial configuration

```
enable
configure terminal
interface fastethernet 0/0
 ip address 192.168.10.1 255.255.255.0
 no shutdown
exit
ip dhcp pool TESTPOOL
 network 192.168.10.0 255.255.255.0
 default-router 192.168.10.1
exit
end
```

Confirm the working state before breaking anything: PC0 → Desktop → IP
Configuration → DHCP must report "DHCP request successful."

## 3. Fault injection

```
enable
configure terminal
 no service dhcp
end
```

## 4. Expected symptom

PC0 → Desktop → IP Configuration → DHCP reports `DHCP request failed.` and
receives no address. Other connectivity is unaffected — a statically addressed
host on 192.168.10.0/24 can still ping 192.168.10.1.

## 5. Evidence to collect

```
show ip interface brief
show running-config | include dhcp
show ip dhcp pool
```

## 6. Expected diagnosis

DHCP service is globally disabled on the router. The pool is present and
correct; the service that would answer DISCOVER messages is switched off.

Deterministic finding: `dhcp_service_disabled` → FAIL / CRITICAL, citing the
literal `no service dhcp` line.

## 7. Fix

```
enable
configure terminal
 service dhcp
end
```

## 8. Verification

```
show running-config | include service dhcp
```

`no service dhcp` no longer appears; PC0 leases successfully again.
