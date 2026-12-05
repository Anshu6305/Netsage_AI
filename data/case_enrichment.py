"""
NetSage AI - per-case enrichment layer.

`data/case_source.json` holds the originally authored case content
(symptom, topology note, `show` capture, expected fault). This module adds
the fields the project brief asks for beyond that minimum:

    extra_evidence        additional, technically consistent `show` output
                          appended to the capture so the deterministic rule
                          checker has the same information a real engineer
                          would have collected
    next_command          the single next command a human should run
    expected_fix          the recommended remediation (a recommendation --
                          NetSage never applies configuration itself)
    verification_command  what to run after the fix
    expected_verification what a successful fix looks like in that output
    difficulty            easy | moderate | hard
    expected_routes       routing baseline for the `missing_route` rule
                          (device -> networks that SHOULD be reachable)

PROVENANCE: every line here is authored lab content, not a capture from a
running device. See docs/PACKET_TRACER.md.
"""

# case_id -> enrichment
ENRICHMENT: dict[str, dict] = {

# ------------------------------------------------------------------ VLAN
"C001": dict(
    difficulty="easy",
    extra_evidence="""PC-A> show ip
IP Address......................: 192.168.20.10
Subnet Mask.....................: 255.255.255.0
Default Gateway.................: 192.168.20.1""",
    next_command="show running-config | section vlan",
    expected_fix="On SW1: `configure terminal` -> `vlan 20` -> `name MARKETING` -> `end`. "
                 "Creating the VLAN in the database brings the already-configured access "
                 "port Fa0/5 out of its inactive state.",
    verification_command="show vlan brief",
    expected_verification="VLAN 20 is listed as active and Fa0/5 appears in its port list; "
                          "`show interfaces fa0/5 switchport` no longer reports "
                          "'Access Mode VLAN: 20 (Inactive)'.",
),
"C002": dict(
    difficulty="moderate",
    extra_evidence="""SW1# show vlan brief
VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Fa0/1, Fa0/2
10   SALES                            active    Fa0/6, Fa0/7
20   MARKETING                        active    Fa0/9, Fa0/10
30   ENGINEERING                      active    Fa0/12
SW1# show interfaces fa0/12 switchport
Name: Fa0/12
Switchport: Enabled
Administrative Mode: static access
Operational Mode: static access
Access Mode VLAN: 30 (ENGINEERING)""",
    next_command="show interfaces trunk (on SW2's side of the same link)",
    expected_fix="On SW1 Gi0/1 (and the matching port on SW2): "
                 "`switchport trunk allowed vlan add 30`.",
    verification_command="show interfaces trunk",
    expected_verification="Gi0/1's 'Vlans allowed on trunk' list reads 1,10,20,30 and VLAN 30 "
                          "also appears under 'Vlans allowed and active in management domain'.",
),
"C003": dict(
    difficulty="easy",
    extra_evidence="""PC-B> ipconfig /all
IP Address......................: 192.168.10.34
Subnet Mask.....................: 255.255.255.0
Default Gateway.................: 192.168.10.1""",
    next_command="show mac address-table interface fa0/8",
    expected_fix="On SW1: `interface fa0/8` -> `switchport access vlan 20`. Then release/renew "
                 "PC-B's DHCP lease so it picks up a VLAN 20 address.",
    verification_command="show interfaces fa0/8 switchport",
    expected_verification="'Access Mode VLAN: 20 (MARKETING)' and PC-B's next lease comes from "
                          "192.168.20.0/24.",
),
"C004": dict(
    difficulty="moderate",
    next_command="show interfaces gi0/2 switchport (confirm the configured native VLAN on each end)",
    expected_fix="Agree one native VLAN for the link. On SW1: `interface gi0/2` -> "
                 "`switchport trunk native vlan 99` (or set SW3's Gi0/1 back to 1). Both ends "
                 "must match.",
    verification_command="show interfaces trunk",
    expected_verification="Both switches report the same Native vlan value and the "
                          "%CDP-4-NATIVE_VLAN_MISMATCH log messages stop.",
),

# --------------------------------------------------------------- Gateway
"C005": dict(
    difficulty="easy",
    extra_evidence="""R1# show ip interface brief
Interface              IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0     unassigned      YES unset  up                    up
GigabitEthernet0/0.10  192.168.10.1    YES manual up                    up
GigabitEthernet0/0.20  192.168.20.1    YES manual up                    up
R1# show running-config interface gi0/0.10
interface GigabitEthernet0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0""",
    next_command="show ip interface brief (on R1, to confirm the real VLAN 10 gateway address)",
    expected_fix="On PC-C, change the default gateway from 192.168.10.254 to 192.168.10.1. "
                 "No router-side change is required -- R1's Gi0/0.10 is already correct.",
    verification_command="PC-C> ping 192.168.10.1  then  PC-C> ping 192.168.20.10",
    expected_verification="Both pings reply. `show ip` on PC-C reports "
                          "'Default Gateway: 192.168.10.1'.",
),
"C006": dict(
    difficulty="easy",
    next_command="show running-config interface gi0/0.10",
    expected_fix="On R1: `interface gigabitethernet0/0.10` -> `no shutdown`.",
    verification_command="show ip interface brief",
    expected_verification="GigabitEthernet0/0.10 shows status 'up' and protocol 'up'; VLAN 10 "
                          "hosts can reach 192.168.10.1 again.",
),
"C007": dict(
    difficulty="moderate",
    next_command="show mac address-table address 001a.2b3c.4d5e (locate the offending port)",
    expected_fix="Trace MAC 001a.2b3c.4d5e to its switch port, then reassign that server's NIC "
                 "to an unused address in 192.168.30.0/24. Do not change R1 -- the router is "
                 "the legitimate owner of 192.168.30.1.",
    verification_command="show arp | include 192.168.30.1",
    expected_verification="Exactly one MAC (R1's 00E0.F7B2.0A01) answers for 192.168.30.1, and "
                          "PC-D's arp -a shows a single stable entry.",
),
"C008": dict(
    difficulty="moderate",
    extra_evidence="""R1# show running-config interface gi0/0.40
interface GigabitEthernet0/0.40
 encapsulation dot1Q 40
 ip address 192.168.40.1 255.255.255.0""",
    next_command="show running-config interface gi0/0.40 (confirm which side holds the wrong mask)",
    expected_fix="On PC-E, correct the subnet mask from 255.255.255.192 to 255.255.255.0. "
                 "R1's Gi0/0.40 already carries the correct /24 and must be left alone.",
    verification_command="PC-E> show ip  then  PC-E> ping 192.168.40.1",
    expected_verification="Subnet Mask reads 255.255.255.0 and the gateway ping replies.",
),

# ------------------------------------------------------------------ DHCP
"C009": dict(
    difficulty="moderate",
    next_command="show ip dhcp conflict",
    expected_fix="On R1: `ip dhcp pool VLAN20-POOL` -> "
                 "`network 192.168.20.0 255.255.255.0`, keeping "
                 "`ip dhcp excluded-address 192.168.20.1 192.168.20.9` so statics stay protected.",
    verification_command="show ip dhcp pool VLAN20-POOL",
    expected_verification="'Total addresses' rises to 254 and 'Leased addresses' is well below "
                          "it; new clients lease successfully.",
),
"C010": dict(
    difficulty="easy",
    extra_evidence="""PC-F> show ip
IP Address......................: 192.168.13.10
Subnet Mask.....................: 255.255.255.0
Default Gateway.................: 192.168.30.1
R1# show running-config interface gi0/0.30
interface GigabitEthernet0/0.30
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0""",
    next_command="show running-config | section ip dhcp pool VLAN30-POOL",
    expected_fix="On R1: `ip dhcp pool VLAN30-POOL` -> `network 192.168.30.0 255.255.255.0` -> "
                 "`default-router 192.168.30.1`. Then have PC-F release and renew.",
    verification_command="show ip dhcp binding",
    expected_verification="Bindings are issued from 192.168.30.0/24 and PC-F's gateway is "
                          "on its own subnet.",
),
"C011": dict(
    difficulty="moderate",
    extra_evidence="""R1# show ip interface brief
Interface              IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0.40  192.168.40.1    YES manual up                    up
GigabitEthernet0/0.99  192.168.99.1    YES manual up                    up""",
    next_command="show ip dhcp server statistics",
    expected_fix="On R1: `interface gigabitethernet0/0.40` -> `ip helper-address 192.168.99.10`.",
    verification_command="show ip dhcp binding",
    expected_verification="A VLAN 40 client appears in the binding table with a "
                          "192.168.40.0/24 address after a DHCP renew.",
),
"C012": dict(
    difficulty="easy",
    next_command="show ip dhcp pool",
    expected_fix="On R1: `configure terminal` -> `service dhcp`.",
    verification_command="show ip dhcp binding",
    expected_verification="Clients start appearing in the binding table again; "
                          "`show running-config | include dhcp` no longer shows `no service dhcp`.",
),

# ------------------------------------------------------------------- DNS
"C013": dict(
    difficulty="moderate",
    extra_evidence="""PC-G> show ip
IP Address......................: 192.168.10.42
Subnet Mask.....................: 255.255.255.0
Default Gateway.................: 192.168.10.1
DNS Server......................: 8.8.8.8
PC-G> ping 192.168.99.10
Reply from 192.168.99.10: bytes=32 time=2ms TTL=254""",
    next_command="show running-config | section ip dhcp pool VLAN10-POOL",
    expected_fix="On R1: `ip dhcp pool VLAN10-POOL` -> `dns-server 192.168.99.10`. The client "
                 "needs no manual change -- it will pick the new server up on lease renewal.",
    verification_command="PC-G> ipconfig /renew  then  PC-G> nslookup fileserver.corp.local",
    expected_verification="PC-G's DNS Server reads 192.168.99.10 and the lookup returns "
                          "192.168.99.15.",
),
"C014": dict(
    difficulty="moderate",
    next_command="show ip interface gi0/0.20 (confirm which direction ACL 120 is applied)",
    expected_fix="On R1: `ip access-list extended 120` -> insert "
                 "`permit udp 192.168.20.0 0.0.0.255 host 192.168.99.10 eq 53` (and the tcp/53 "
                 "equivalent) ahead of the implicit deny.",
    verification_command="show access-lists 120",
    expected_verification="The DNS permit entry is present with a rising match counter, and "
                          "VLAN 20 clients resolve names.",
),
"C015": dict(
    difficulty="easy",
    extra_evidence="""PC-H> nslookup intranet.corp.local
Server:  192.168.99.10
Address: 192.168.99.10
Name:    intranet.corp.local
Address: 192.168.99.2
PC-H> ping 192.168.99.20
Reply from 192.168.99.20: bytes=32 time=1ms TTL=128
PC-H> ping 192.168.99.2
Request timed out. (4/4 lost)""",
    next_command="show hosts (on DNS-SRV, to confirm the stored A record)",
    expected_fix="On the DNS server, correct the A record for intranet.corp.local from "
                 "192.168.99.2 to 192.168.99.20 (the live intranet server).",
    verification_command="PC-H> nslookup intranet.corp.local",
    expected_verification="The lookup returns 192.168.99.20 and the site loads.",
),
"C016": dict(
    difficulty="easy",
    next_command="show ip (on a working DHCP client, to read the correct DNS server address)",
    expected_fix="On PC-I, change the static DNS server from 192.168.99.5 to 192.168.99.10 -- "
                 "or switch the host to DHCP so it tracks future migrations automatically.",
    verification_command="PC-I> nslookup fileserver.corp.local",
    expected_verification="The lookup succeeds and returns 192.168.99.15.",
),

# --------------------------------------------------------------- Routing
"C017": dict(
    difficulty="easy",
    expected_routes={"R1": ["203.0.113.0/24", "10.0.0.0/30", "192.168.10.0/24"]},
    next_command="show ip route 203.0.113.0",
    expected_fix="On R1: `ip route 203.0.113.0 255.255.255.0 10.0.0.2` (or advertise the "
                 "network in the IGP if one is in use).",
    verification_command="show ip route",
    expected_verification="An 'S 203.0.113.0/24 [1/0] via 10.0.0.2' entry appears and VLAN "
                          "hosts can reach R2's LAN.",
),
"C018": dict(
    difficulty="moderate",
    extra_evidence="""R1# show ip route
     10.0.0.0/30 is directly connected, Serial0/0/0
     192.168.10.0/24 is directly connected, GigabitEthernet0/0.10
R1# show ip ospf neighbor
(no output -- no neighbours in FULL state)""",
    expected_routes={"R1": ["203.0.113.0/24", "10.0.0.0/30"]},
    next_command="show ip ospf interface serial0/0/0",
    expected_fix="On R2: `router ospf 1` -> `no network 10.0.0.0 0.0.0.3 area 1` -> "
                 "`network 10.0.0.0 0.0.0.3 area 0`. Both ends of a link must be in the same area.",
    verification_command="show ip ospf neighbor",
    expected_verification="R2 appears in FULL/DR or FULL/BDR state and 203.0.113.0/24 shows as "
                          "an 'O' route in `show ip route` on R1.",
),
"C019": dict(
    difficulty="moderate",
    next_command="show ip route 10.0.0.6 (check whether the next hop is even reachable)",
    expected_fix="On R1: `no ip route 172.16.5.0 255.255.255.0 10.0.0.6` then "
                 "`ip route 172.16.5.0 255.255.255.0 10.0.0.2`.",
    verification_command="show ip route static  then  ping a host in 172.16.5.0/24",
    expected_verification="The static route reads 'via 10.0.0.2' and end-to-end pings succeed.",
),
"C020": dict(
    difficulty="hard",
    extra_evidence="""R2# show ip route
     10.0.0.0/30 is directly connected, Serial0/0/0
     203.0.113.0/24 is directly connected, GigabitEthernet0/0
R2# show ip ospf neighbor
(no output -- adjacency never reaches FULL)""",
    expected_routes={"R2": ["192.168.20.0/24", "10.0.0.0/30"]},
    next_command="show ip ospf interface brief",
    expected_fix="On R1: `router ospf 1` -> `no passive-interface Serial0/0/0` -> "
                 "`passive-interface GigabitEthernet0/0.20`. The LAN edge should be passive; "
                 "the WAN link must not be.",
    verification_command="show ip ospf neighbor  then  show ip route (on R2)",
    expected_verification="R1 and R2 reach FULL adjacency and R2 lists 192.168.20.0/24 as an "
                          "'O' route.",
),

# ------------------------------------------------------------------- ACL
"C021": dict(
    difficulty="moderate",
    next_command="show ip interface gi0/0.10 (confirm where ACL 101 is applied)",
    expected_fix="Add the missing permit ahead of the implicit deny, e.g. "
                 "`ip access-list extended 101` -> "
                 "`permit tcp 192.168.10.0 0.0.0.255 host 192.168.99.15 eq 445`.",
    verification_command="show access-lists 101",
    expected_verification="The new entry is present and its match counter increments as "
                          "clients connect.",
),
"C022": dict(
    difficulty="moderate",
    next_command="show ip interface gi0/0.30",
    expected_fix="Re-apply the ACL in the correct direction: on Gi0/0.30, "
                 "`no ip access-group 102 in` then `ip access-group 102 out`. The ACL "
                 "itself needs no change.",
    verification_command="show ip interface gi0/0.30",
    expected_verification="'Outgoing access list is 102' with 'Inbound access list is not "
                          "set', and VLAN 30 clients can open new sessions again while "
                          "unsolicited inbound connections are still dropped.",
),
"C023": dict(
    difficulty="hard",
    next_command="show access-lists 103 (read the entries in sequence order)",
    expected_fix="Remove the stray blanket deny that shadows the real policy: "
                 "`ip access-list extended 103` -> `no 10`. That leaves "
                 "`deny tcp any any eq 23` followed by `permit ip any any`, which is the "
                 "intended order.",
    verification_command="show access-lists 103",
    expected_verification="Entry 10 is gone; the deny-Telnet and permit-everything-else "
                          "entries now show rising match counters, and guest devices reach "
                          "the internet while Telnet stays blocked.",
),
"C024": dict(
    difficulty="moderate",
    next_command="show ip interface brief | include Gigabit",
    expected_fix="Remove the ACL from the interface it was applied to in error and apply it to "
                 "the intended interface with `ip access-group <acl> in`.",
    verification_command="show ip interface <intended-interface>",
    expected_verification="The ACL is listed on the intended interface only, and the "
                          "unintended blocking stops.",
),

# ------------------------------------------------------------------- NAT
"C025": dict(
    difficulty="moderate",
    next_command="show ip nat statistics",
    expected_fix="Mark the interfaces: on the LAN subinterface `ip nat inside`, on the WAN "
                 "interface `ip nat outside`. Without both, NAT never engages.",
    verification_command="show ip nat translations",
    expected_verification="Translation entries appear for inside hosts and outbound "
                          "connectivity works.",
),
"C026": dict(
    difficulty="hard",
    next_command="show access-lists 1",
    expected_fix="Correct the wildcard on entry 20 so it covers the whole VLAN 30 subnet: "
                 "`ip access-list standard 1` -> `no 20` -> "
                 "`20 permit 192.168.30.0 0.0.0.255`.",
    verification_command="show access-lists 1  then  show ip nat translations",
    expected_verification="Entry 20 reads wildcard 0.0.0.255 and its match counter rises; "
                          "VLAN 30 hosts appear in the translation table alongside VLAN 10.",
),
"C027": dict(
    difficulty="hard",
    next_command="show ip nat translations | include 80",
    expected_fix="Remove the conflicting static NAT entry and re-map the second server to a "
                 "different outside port (or a different outside address).",
    verification_command="show ip nat translations",
    expected_verification="Each inside server has its own unambiguous outside "
                          "address/port pair.",
),
"C028": dict(
    difficulty="moderate",
    next_command="show ip interface brief",
    expected_fix="Point the overload rule at the interface that is actually up and carrying "
                 "the default route: `ip nat inside source list 1 interface Serial0/1/0 overload`, "
                 "and remove the stale statement.",
    verification_command="show ip nat translations",
    expected_verification="Inside hosts appear translated behind the Serial0/1/0 address.",
),

# -------------------------------------------------------------- Wireless
"C029": dict(
    difficulty="easy",
    next_command="show dot11 associations",
    expected_fix="Update Laptop-A's saved Wi-Fi profile with the AP's current WPA2 passphrase. "
                 "The AP configuration is correct and should not be changed.",
    verification_command="show dot11 associations",
    expected_verification="Laptop-A's MAC appears in the association table and it receives "
                          "an address on the SSID's VLAN.",
),
"C030": dict(
    difficulty="moderate",
    next_command="show dot11 associations  (and re-read the AP's configured SSID string exactly)",
    expected_fix="Correct Laptop-B's manually entered SSID to exactly 'CorpWiFi-5G'. Leave the "
                 "SSID hidden -- `no guest-mode` is the intended design here, not the fault.",
    verification_command="show dot11 associations",
    expected_verification="Laptop-B associates to CorpWiFi-5G while the SSID remains "
                          "non-broadcast.",
),
"C031": dict(
    difficulty="moderate",
    next_command="show running-config interface Dot11Radio0",
    expected_fix="On the AP: `interface Dot11Radio0` -> `ssid CorpWiFi` -> `vlan 10`.",
    verification_command="show dot11 associations  then check a staff client's address",
    expected_verification="Staff clients on CorpWiFi receive 192.168.10.0/24 addresses and "
                          "reach staff shares.",
),
"C032": dict(
    difficulty="moderate",
    next_command="show access-lists 150",
    expected_fix="On R1: `interface gigabitethernet0/0.50` -> `ip access-group 150 in`. "
                 "The ACL itself is already correct.",
    verification_command="show ip interface gi0/0.50",
    expected_verification="'Inbound access list is 150' and a guest client can no longer "
                          "reach 192.168.99.0/24 while internet access still works.",
),
}


# A deliberately healthy topology used as the rule checker's control case.
# It must produce zero FAIL findings -- if it ever does, the checker has a
# false-positive bug.
CONTROL_CASE = {
    "case_id": "CTRL-000",
    "category": "Control",
    "severity": "Info",
    "osi_layer": "n/a",
    "concept_tag": "Healthy control topology (no fault present)",
    "difficulty": "easy",
    "symptom": "No user complaint. This is a baseline capture from a known-good segment, "
               "used to prove the rule checker does not invent findings.",
    "topology_note": "R1 router-on-a-stick with VLAN 10 and VLAN 20 subinterfaces; SW1 has "
                     "both VLANs in its database and a trunk to R1 allowing both.",
    "show_output": """R1# show ip interface brief
Interface              IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0     unassigned      YES unset  up                    up
GigabitEthernet0/0.10  192.168.10.1    YES manual up                    up
GigabitEthernet0/0.20  192.168.20.1    YES manual up                    up
R1# show running-config interface gi0/0.10
interface GigabitEthernet0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
R1# show running-config interface gi0/0.20
interface GigabitEthernet0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
R1# show ip route
     10.0.0.0/30 is directly connected, Serial0/0/0
     192.168.10.0/24 is directly connected, GigabitEthernet0/0.10
     192.168.20.0/24 is directly connected, GigabitEthernet0/0.20
SW1# show vlan brief
VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Fa0/1, Fa0/2
10   SALES                            active    Fa0/5, Fa0/6
20   MARKETING                        active    Fa0/9, Fa0/10
SW1# show interfaces fa0/5 switchport
Name: Fa0/5
Switchport: Enabled
Administrative Mode: static access
Operational Mode: static access
Access Mode VLAN: 10 (SALES)
SW1# show interfaces trunk
Port        Mode         Encapsulation  Status        Native vlan
Gi0/1       on           802.1q         trunking      1
Port        Vlans allowed on trunk
Gi0/1       1,10,20
PC-A> show ip
IP Address......................: 192.168.10.25
Subnet Mask.....................: 255.255.255.0
Default Gateway.................: 192.168.10.1
R1# show arp
Protocol  Address          Age(min)  Hardware Addr     Type   Interface
Internet  192.168.10.1     -         00E0.F7B2.0A01    ARPA   GigabitEthernet0/0.10
Internet  192.168.10.25    4         0060.5C1A.3B41    ARPA   GigabitEthernet0/0.10""",
    "expected_fault": "No fault. Control case.",
    "expected_routes": {"R1": ["192.168.10.0/24", "192.168.20.0/24", "10.0.0.0/30"]},
    "next_command": "n/a - nothing to investigate",
    "expected_fix": "n/a - no fix required",
    "verification_command": "n/a",
    "expected_verification": "n/a",
}


# ---------------------------------------------------------------- provenance
# Three honest tiers, applied per case. Nothing is upgraded to a tier it does
# not earn.
#
#   verified_packet_tracer     Built and broken in Packet Tracer, with
#                              screenshots of the session. Only PT-DHCP-001
#                              qualifies, and it lives in data/real_lab_cases/.
#
#   reproducible_lab_scenario  Authored, but the topology, the initial
#                              configuration and the injected fault are all
#                              things Packet Tracer genuinely supports, so a
#                              reviewer can rebuild the case and confirm the
#                              evidence for themselves. The lab spec generated
#                              into data/reproducible_labs/<case_id>/ has the
#                              steps.
#
#   synthetic_evaluation       Authored, and NOT faithfully reproducible in
#                              Packet Tracer - usually because the evidence is
#                              in the style of a platform Packet Tracer does
#                              not emulate (autonomous-AP IOS, an IOS DNS
#                              server), or because the failure mode depends on
#                              behaviour Packet Tracer does not model. Still
#                              technically coherent and useful for evaluating
#                              the pipeline, but a reviewer cannot reproduce it
#                              on a device.
DEFAULT_PROVENANCE = "reproducible_lab_scenario"

PROVENANCE_OVERRIDES: dict[str, tuple[str, str]] = {
    "C015": ("synthetic_evaluation",
             "The evidence is styled as `show hosts` output from an IOS device acting as a "
             "DNS server. Packet Tracer's Server-PT holds DNS records in a GUI service panel "
             "and emits no equivalent CLI output, so this capture cannot be reproduced there. "
             "The underlying fault - a stale A record - is real and the case is technically "
             "coherent; only the evidence format is not reproducible."),
    "C027": ("synthetic_evaluation",
             "Depends on how IOS shadows a second static NAT entry that reuses an outside "
             "address/port pair. Packet Tracer does not model that contention faithfully, so "
             "the observed behaviour cannot be reproduced there."),
    "C029": ("synthetic_evaluation",
             "The evidence is autonomous-AP IOS (`dot11` SSID stanzas, `show dot11 "
             "associations`). Packet Tracer's AP-PT is configured through a GUI and does not "
             "produce this CLI output. The WPA2 passphrase-mismatch fault itself is real and "
             "can be demonstrated in Packet Tracer, but not with this evidence."),
    "C030": ("synthetic_evaluation",
             "Same reason as C029: autonomous-AP IOS evidence (`guest-mode` under an SSID "
             "stanza) that Packet Tracer's AP-PT does not emit."),
    "C031": ("synthetic_evaluation",
             "Per-SSID VLAN binding under `interface Dot11Radio0` is an autonomous-AP IOS "
             "feature. Packet Tracer's AP-PT does not support multiple SSID-to-VLAN mappings, "
             "so neither the configuration nor the evidence is reproducible there."),
}


def provenance_for(case_id: str) -> tuple[str, str]:
    """Return (provenance_tier, reproduction_note) for a case."""
    if case_id in PROVENANCE_OVERRIDES:
        return PROVENANCE_OVERRIDES[case_id]
    return (DEFAULT_PROVENANCE,
            "Authored for this project, but the topology, the initial configuration and the "
            "injected fault are all supported by Packet Tracer. A reviewer can rebuild it "
            "from the lab spec and confirm the evidence independently.")
