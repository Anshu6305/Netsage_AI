# Reproducible lab specifications

One folder per case, each in the same eight-section format: topology, initial configuration, fault injection, expected symptom, evidence commands, expected diagnosis, fix, verification.

**These are generated.** Rebuild them with `python3 scripts/build_lab_specs.py` after changing the dataset — do not edit them by hand.

## What the provenance tiers mean here

| Tier | Can a reviewer reproduce it? |
| --- | --- |
| `verified_packet_tracer` | Yes — and screenshots of the original session are included |
| `reproducible_lab_scenario` | Yes — Packet Tracer supports the topology and the fault, though the supplied text was authored |
| `synthetic_evaluation` | No — the spec says why |

## Index

### `verified_packet_tracer` — 1 case(s)

- [`PT-DHCP-001`](PT-DHCP-001/README.md) — DHCP · DHCP service globally disabled

### `reproducible_lab_scenario` — 27 case(s)

- [`C001`](C001/README.md) — VLAN · VLAN not created on switch
- [`C002`](C002/README.md) — VLAN · VLAN not allowed on trunk
- [`C003`](C003/README.md) — VLAN · Access port assigned wrong VLAN
- [`C004`](C004/README.md) — VLAN · Native VLAN mismatch on trunk
- [`C005`](C005/README.md) — Gateway · Wrong default gateway on host
- [`C006`](C006/README.md) — Gateway · Gateway subinterface down
- [`C007`](C007/README.md) — Gateway · Duplicate gateway IP
- [`C008`](C008/README.md) — Gateway · Gateway on wrong subnet (mask mismatch)
- [`C009`](C009/README.md) — DHCP · DHCP pool exhausted
- [`C010`](C010/README.md) — DHCP · DHCP pool network mismatch
- [`C011`](C011/README.md) — DHCP · Missing ip helper-address for relayed DHCP
- [`C012`](C012/README.md) — DHCP · DHCP service disabled
- [`C013`](C013/README.md) — DNS · Wrong DNS server pushed via DHCP
- [`C014`](C014/README.md) — DNS · ACL blocking DNS (port 53)
- [`C016`](C016/README.md) — DNS · Stale static DNS on client
- [`C017`](C017/README.md) — Routing · Missing static route
- [`C018`](C018/README.md) — Routing · OSPF neighbor down - network statement mismatch
- [`C019`](C019/README.md) — Routing · Wrong next-hop on static route
- [`C020`](C020/README.md) — Routing · Passive-interface suppressing updates
- [`C021`](C021/README.md) — ACL · Missing permit entry (implicit deny)
- [`C022`](C022/README.md) — ACL · ACL applied in wrong direction
- [`C023`](C023/README.md) — ACL · ACL statement ordering blocks intended traffic
- [`C024`](C024/README.md) — ACL · ACL applied to wrong interface
- [`C025`](C025/README.md) — NAT · Missing inside/outside interface designation
- [`C026`](C026/README.md) — NAT · NAT ACL wildcard mask typo
- [`C028`](C028/README.md) — NAT · NAT overload rule references wrong outside interface
- [`C032`](C032/README.md) — Wireless · Guest SSID not isolated from internal VLAN

### `synthetic_evaluation` — 5 case(s)

- [`C015`](C015/README.md) — DNS · Wrong A record / typo in DNS zone
- [`C027`](C027/README.md) — NAT · Static NAT port conflict
- [`C029`](C029/README.md) — Wireless · Security/passphrase mismatch
- [`C030`](C030/README.md) — Wireless · SSID mismatch with hidden network
- [`C031`](C031/README.md) — Wireless · SSID mapped to wrong VLAN
