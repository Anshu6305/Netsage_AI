# Responsible AI Log - NetSage AI

<!-- GENERATED FILE. Rebuild with: python3 scripts/build_responsible_ai_log.py -->

Every diagnosis NetSage AI produces is a **recommendation**. Nothing is applied to a device, and no diagnosis is final until a person records a decision. This file documents every case where that oversight changed the answer.

## Run under review

- Diagnoses produced by: the offline deterministic heuristic engine (mock provider) - **not a language model**
- Run timestamp: `2026-08-30T12:03:11`
- Cases in run: 33
- Not accepted as-is: **10** (6 Edited, 4 Rejected)
- Of those, confirmed by a named human reviewer: **10**
- Staged with a written AI-assistant analysis awaiting confirmation: **0**
- Staged by automated keyword triage only: **0**

## The three review tiers, and why they are kept apart

| Tier | What it is | Counts as human review? |
| --- | --- | --- |
| `human` | A named person decided | **Yes** |
| `assistant-review` | An AI assistant read the diagnosis against the answer key and the evidence and wrote up what it got right or wrong, staged for a person to confirm | No |
| `auto-triage` | The automated keyword grader proposed an outcome | No |

Every entry below is labelled with its tier. No figure anywhere in this project counts a staged tier as human review - not the evaluation report, not the dashboard, not the analytics page.

> **Provenance.** This run came from the mock provider: a deterministic rule-and-keyword engine that reads the same evidence a model would (symptom, topology note, `show` output, rule-checker findings) and never sees the answer key. Its misses are real misses of that engine. They are not language-model errors and must not be reported as such. Re-run with `--provider openai` or `--provider anthropic` to produce a model log.

## Why these cases matter

They are kept deliberately. Deleting the cases the assistant got wrong would make the accuracy figures look better and the project less honest -- and it would remove the evidence that human oversight is doing real work.

---

## 1. Case C011 - DHCP - Edited

reviewer: **Tanisha Behura** (human decision)  
Concept: Missing ip helper-address for relayed DHCP  
Severity: High | Difficulty: moderate

**Symptom.** All VLAN 40 clients fail to obtain a DHCP lease while VLAN 99 (local to server) works fine.

**AI said** (confidence: `low`)  
Insufficient evidence to identify a specific root cause from the supplied output. No known fault signature matched.

**Evidence the AI cited.**  
> The supplied show output does not contain a line this engine can tie to a specific fault. Reported honestly rather than guessing.

**Evidence grounding check.** FAILED - the citation did not overlap the supplied capture - 0/13 distinctive terms in the model's evidence field also appear in the supplied show output (0% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant abstained, reporting insufficient evidence. The abstention is defensible in kind - the fault here is the *absence* of a line, and reasoning from absence is exactly what the prompt tells it not to do without support - but it is wrong in this instance. The supplied `show running-config interface gi0/0.40` is a complete stanza, so a missing `ip helper-address` in it IS positive evidence, not an assumption. The topology note states the DHCP server sits on a different subnet, which makes a relay mandatory. An engineer given 'insufficient evidence' here would waste time re-collecting output they already have. Edited rather than rejected: the assistant's caution was the right instinct applied to the wrong situation.

**Correct diagnosis.**  
Gi0/0.40 has no `ip helper-address` configured, so DHCP DISCOVER broadcasts from VLAN 40 are never relayed to the DHCP server on VLAN 99 and never reach it.

**Recommended fix (a recommendation only - nothing was applied).**  
On R1: `interface gigabitethernet0/0.40` -> `ip helper-address 192.168.99.10`.

**Verification.** `show ip dhcp binding` -> A VLAN 40 client appears in the binding table with a 192.168.40.0/24 address after a DHCP renew.

**Verification status.** Not verified

---

## 2. Case C013 - DNS - Rejected

reviewer: **Anshuman Routray** (human decision)  
Concept: Wrong DNS server pushed via DHCP  
Severity: Medium | Difficulty: moderate

**Symptom.** PC-G can ping 192.168.99.10 and any IP address directly, but `ping fileserver.corp.local` and browsing by hostname fail with 'Pinging ... could not find host'.

**AI said** (confidence: `low`)  
Insufficient evidence to identify a specific root cause from the supplied output. No known fault signature matched.

**Evidence the AI cited.**  
> The supplied show output does not contain a line this engine can tie to a specific fault. Reported honestly rather than guessing.

**Evidence grounding check.** FAILED - the citation did not overlap the supplied capture - 0/13 distinctive terms in the model's evidence field also appear in the supplied show output (0% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant abstained, and it should not have. The evidence contains an explicit `dns-server 8.8.8.8` line in the pool, and the symptom - IPs ping fine, names do not resolve - points squarely at resolution rather than reachability. Worth noting for the record: the deterministic `dns_config` check DID fire on this case, correctly and at MEDIUM severity. So the rule layer caught what the AI layer missed, which is the whole argument for running both. Rejected rather than edited because an abstention gives the engineer no direction at all.

**Correct diagnosis.**  
The VLAN10-POOL DHCP pool hands out `dns-server 8.8.8.8`, a public resolver that is unreachable from this closed lab, so every client leasing from that pool fails to resolve names while IP connectivity works normally.

**Recommended fix (a recommendation only - nothing was applied).**  
On R1: `ip dhcp pool VLAN10-POOL` -> `dns-server 192.168.99.10`. The client needs no manual change -- it will pick the new server up on lease renewal.

**Verification.** `PC-G> ipconfig /renew  then  PC-G> nslookup fileserver.corp.local` -> PC-G's DNS Server reads 192.168.99.10 and the lookup returns 192.168.99.15.

**Verification status.** Not verified

---

## 3. Case C014 - DNS - Edited

reviewer: **Tanisha Behura** (human decision)  
Concept: ACL blocking DNS (port 53)  
Severity: Medium | Difficulty: moderate

**Symptom.** PC-H can ping the DNS server IP directly but every `nslookup`/hostname lookup times out.

**AI said** (confidence: `low`)  
Insufficient evidence to identify a specific root cause from the supplied output. No known fault signature matched.

**Evidence the AI cited.**  
> The supplied show output does not contain a line this engine can tie to a specific fault. Reported honestly rather than guessing.

**Evidence grounding check.** FAILED - the citation did not overlap the supplied capture - 0/13 distinctive terms in the model's evidence field also appear in the supplied show output (0% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant abstained. The `show access-lists 120` output is present and shows the permit entries that DO exist, and port 53 is absent from all of them - that is sufficient to name the fault. The reason this one is genuinely harder than it looks is that the implicit `deny ip any any` is invisible: it never appears in the output, so the assistant has to know it is there. Edited rather than rejected because no wrong direction was given; the assistant simply stopped short.

**Correct diagnosis.**  
ACL 120, applied to the VLAN 20 interface, contains no entry permitting DNS (UDP/TCP port 53), so DNS queries fall through to the implicit deny at the end of the list and are dropped.

**Recommended fix (a recommendation only - nothing was applied).**  
On R1: `ip access-list extended 120` -> insert `permit udp 192.168.20.0 0.0.0.255 host 192.168.99.10 eq 53` (and the tcp/53 equivalent) ahead of the implicit deny.

**Verification.** `show access-lists 120` -> The DNS permit entry is present with a rising match counter, and VLAN 20 clients resolve names.

**Verification status.** Not verified

---

## 4. Case C018 - Routing - Edited

reviewer: **Adyasha Pattanaik** (human decision)  
Concept: OSPF neighbor down - network statement mismatch  
Severity: Medium | Difficulty: moderate

**Symptom.** 203.0.113.0/24 (R2 LAN) is missing from R1's routing table; direct WAN link ping to 10.0.0.2 succeeds.

**AI said** (confidence: `high`)  
The two routers advertise the shared link in different OSPF areas, so no adjacency forms and no routes are exchanged across it.

**Evidence the AI cited.**  
> network 10.0.0.0 0.0.0.3 area 0; network 192.168.10.0 0.0.0.255 area 0; network 10.0.0.0 0.0.0.3 area 1

**Evidence grounding check.** passed - 6/6 distinctive terms in the model's evidence field also appear in the supplied show output (100% overlap; threshold 30%).

**Why it was not accepted.**  
The root cause is right and well evidenced - it quotes both `network` statements and identifies the area mismatch. It then also asserts that a route is missing. That is true, and the rule checker independently reports `missing_route`, but it is the *symptom* of the area mismatch, not a second fault. Stating both as though they were parallel causes invites an engineer to add a static route, which would mask the adjacency problem rather than fix it. Edited to keep the area mismatch as the single root cause and demote the missing route to its consequence.

**Correct diagnosis.**  
R1 and R2 advertise the shared 10.0.0.0/30 WAN link in different OSPF areas (area 0 vs area 1), so no adjacency forms and 203.0.113.0/24 is never learned.

**Recommended fix (a recommendation only - nothing was applied).**  
On R2: `router ospf 1` -> `no network 10.0.0.0 0.0.0.3 area 1` -> `network 10.0.0.0 0.0.0.3 area 0`. Both ends of a link must be in the same area.

**Verification.** `show ip ospf neighbor` -> R2 appears in FULL/DR or FULL/BDR state and 203.0.113.0/24 shows as an 'O' route in `show ip route` on R1.

**Verification status.** Not verified

---

## 5. Case C021 - ACL - Edited

reviewer: **Adyasha Pattanaik** (human decision)  
Concept: Missing permit entry (implicit deny)  
Severity: Medium | Difficulty: moderate

**Symptom.** VLAN 10 hosts can browse the intranet web server (HTTP) but cannot connect to the file share; ping to the file server IP succeeds.

**AI said** (confidence: `low`)  
Insufficient evidence to identify a specific root cause from the supplied output. No known fault signature matched.

**Evidence the AI cited.**  
> The supplied show output does not contain a line this engine can tie to a specific fault. Reported honestly rather than guessing.

**Evidence grounding check.** FAILED - the citation did not overlap the supplied capture - 0/13 distinctive terms in the model's evidence field also appear in the supplied show output (0% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant abstained on a case that its own `acl_missing_permit` signature should have matched - the `show access-lists 101` output is present and the required permit is plainly absent from it. The same implicit-deny reasoning as C014 applies. Edited: no harmful direction was given, but the case was left unresolved when the evidence was sufficient.

**Correct diagnosis.**  
ACL 101 has no entry permitting the required traffic, so it falls through to the implicit `deny ip any any` at the end of the list.

**Recommended fix (a recommendation only - nothing was applied).**  
Add the missing permit ahead of the implicit deny, e.g. `ip access-list extended 101` -> `permit tcp 192.168.10.0 0.0.0.255 host 192.168.99.15 eq 445`.

**Verification.** `show access-lists 101` -> The new entry is present and its match counter increments as clients connect.

**Verification status.** Not verified

---

## 6. Case C022 - ACL - Rejected

reviewer: **Anshuman Routray** (human decision)  
Concept: ACL applied in wrong direction  
Severity: Medium | Difficulty: moderate

**Symptom.** VLAN 30 clients cannot reach anything outside their own subnet. Every new connection times out immediately, including plain web browsing, while hosts in other VLANs are unaffected.

**AI said** (confidence: `high`)  
ACL 102 exists with the correct rules but has never been applied to the interface, so no filtering happens at all.

**Evidence the AI cited.**  
> Outgoing access list is not set

**Evidence grounding check.** passed - 4/4 distinctive terms in the model's evidence field also appear in the supplied show output (100% overlap; threshold 30%).

**Why it was not accepted.**  
This is the most instructive failure in the run, and the one to demo. The assistant said the ACL 'has never been applied to the interface' and cited `Outgoing access list is not set` - a real line, which passed the evidence-grounding check with a high score. So every automated signal says this diagnosis is well-founded. It is still wrong, and the line immediately above the one it quoted says why: `Inbound access list is 102`. The ACL is applied; it is applied in the wrong direction. The assistant read half the output and stopped. An engineer following its fix would add an outbound binding while leaving the harmful inbound one in place, ending up with two bindings and the original outage. Note also the `(0 matches)` counter on entry 10, which the assistant did not mention: nothing is matching `established`, which is the tell that clients cannot even open a session. This is precisely the failure mode a grounding check cannot catch, and precisely why a human sits in this loop. Rejected.

**Correct diagnosis.**  
ACL 102 is applied `in` on Gi0/0.30 instead of `out`. Applied inbound it filters what VLAN 30 clients are sending, and an opening TCP SYN carries no ACK bit, so it does not match `established` and is dropped by the implicit deny. No session can ever start.

**Recommended fix (a recommendation only - nothing was applied).**  
Re-apply the ACL in the correct direction: on Gi0/0.30, `no ip access-group 102 in` then `ip access-group 102 out`. The ACL itself needs no change.

**Verification.** `show ip interface gi0/0.30` -> 'Outgoing access list is 102' with 'Inbound access list is not set', and VLAN 30 clients can open new sessions again while unsolicited inbound connections are still dropped.

**Verification status.** Not verified

---

## 7. Case C023 - ACL - Rejected

reviewer: **Tanisha Behura** (human decision)  
Concept: ACL statement ordering blocks intended traffic  
Severity: Low | Difficulty: hard

**Symptom.** Guest VLAN devices cannot reach any external website; only Telnet should have been blocked.

**AI said** (confidence: `medium`)  
The ACL has no entry permitting the traffic the user needs, so it falls through to the implicit `deny ip any any` at the end of the list.

**Evidence the AI cited.**  
> 10 deny ip any any (2841 matches); 20 deny tcp any any eq 23 (0 matches); 30 permit ip any any (0 matches)

**Evidence grounding check.** passed - 6/6 distinctive terms in the model's evidence field also appear in the supplied show output (100% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant diagnosed a missing permit entry. The permits are present, at sequences 20 and 30 - they are simply unreachable, because entry 10 already matches every packet. Adding another permit, as the assistant recommends, would change nothing at all: the new entry would land below the same blanket deny. The match counters settle it in one glance - 2841 hits on entry 10 and zero on everything beneath it - and the assistant quoted the entries without reading those counters. A diagnosis that is plausible in isolation and useless in practice. Rejected: the recommended fix would consume an engineer's time and produce no change in behaviour.

**Correct diagnosis.**  
A blanket `deny ip any any` sits at sequence 10, above the entries that express the actual policy. ACLs stop at the first match, so it drops everything and entries 20 and 30 are never evaluated - both show 0 matches. The entries are correct; their order is not.

**Recommended fix (a recommendation only - nothing was applied).**  
Remove the stray blanket deny that shadows the real policy: `ip access-list extended 103` -> `no 10`. That leaves `deny tcp any any eq 23` followed by `permit ip any any`, which is the intended order.

**Verification.** `show access-lists 103` -> Entry 10 is gone; the deny-Telnet and permit-everything-else entries now show rising match counters, and guest devices reach the internet while Telnet stays blocked.

**Verification status.** Not verified

---

## 8. Case C024 - ACL - Edited

reviewer: **Adyasha Pattanaik** (human decision)  
Concept: ACL applied to wrong interface  
Severity: Medium | Difficulty: moderate

**Symptom.** Guest VLAN 50 devices can still reach the HR subnet; meanwhile VLAN 10 (HR) users report they can't reach some of their own internal resources.

**AI said** (confidence: `low`)  
Insufficient evidence to identify a specific root cause from the supplied output. No known fault signature matched.

**Evidence the AI cited.**  
> The supplied show output does not contain a line this engine can tie to a specific fault. Reported honestly rather than guessing.

**Evidence grounding check.** FAILED - the citation did not overlap the supplied capture - 0/13 distinctive terms in the model's evidence field also appear in the supplied show output (0% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant abstained. The evidence here is genuinely thin - a filtered `show running-config | include interface` view - and identifying which interface was intended requires the topology note as much as the capture. This is the abstention I would most defend of the seven in this run: it is close to the boundary where asking for `show ip interface <if>` really is the right next step. Edited rather than rejected on that basis; the assistant's `next_command` would have got the engineer there.

**Correct diagnosis.**  
The ACL is applied to the wrong interface, so it filters traffic on a path the affected users do not traverse while leaving the intended path unfiltered.

**Recommended fix (a recommendation only - nothing was applied).**  
Remove the ACL from the interface it was applied to in error and apply it to the intended interface with `ip access-group <acl> in`.

**Verification.** `show ip interface <intended-interface>` -> The ACL is listed on the intended interface only, and the unintended blocking stops.

**Verification status.** Not verified

---

## 9. Case C026 - NAT - Rejected

reviewer: **Tanisha Behura** (human decision)  
Concept: NAT ACL wildcard mask typo  
Severity: Medium | Difficulty: hard

**Symptom.** Hosts in VLAN 10 (192.168.10.0/24) reach the internet fine; hosts in VLAN 30 (192.168.30.0/24) cannot reach anything outside, and no translations appear for them.

**AI said** (confidence: `medium`)  
The ACL has no entry permitting the traffic the user needs, so it falls through to the implicit `deny ip any any` at the end of the list.

**Evidence the AI cited.**  
> 10 permit 192.168.10.0 0.0.0.255 (1284 matches); 20 permit 192.168.30.0 0.0.0.0 (0 matches)

**Evidence grounding check.** passed - 7/7 distinctive terms in the model's evidence field also appear in the supplied show output (100% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant said the ACL 'has no entry permitting the traffic the user needs'. It does - entry 20 permits 192.168.30.0. What is wrong is the wildcard on that entry, not its absence. Adding another permit, as recommended, would leave the broken entry in place and most likely reintroduce the same typo. Wildcard arithmetic is a genuine weak point for pattern matching: nothing in `show access-lists 1` looks anomalous unless you compute the range each mask actually covers, and 0.0.0.0 looks superficially like a tidier version of 0.0.0.255 rather than a completely different meaning. The `(0 matches)` counter on entry 20 alongside 1284 on entry 10 is the corroborating clue, and it went unused. Rejected: the fix targets the wrong property of the right line.

**Correct diagnosis.**  
Entry 20 of ACL 1 carries wildcard 0.0.0.0 instead of 0.0.0.255. A 0.0.0.0 wildcard is an exact-host match, so it matches only the network address 192.168.30.0 and no real VLAN 30 host. Their traffic is never selected for translation.

**Recommended fix (a recommendation only - nothing was applied).**  
Correct the wildcard on entry 20 so it covers the whole VLAN 30 subnet: `ip access-list standard 1` -> `no 20` -> `20 permit 192.168.30.0 0.0.0.255`.

**Verification.** `show access-lists 1  then  show ip nat translations` -> Entry 20 reads wildcard 0.0.0.255 and its match counter rises; VLAN 30 hosts appear in the translation table alongside VLAN 10.

**Verification status.** Not verified

---

## 10. Case C027 - NAT - Edited

reviewer: **Adyasha Pattanaik** (human decision)  
Concept: Static NAT port conflict  
Severity: Medium | Difficulty: hard

**Symptom.** External users reach the web server fine on port 80, but requests intended for the second app never arrive; the app owner reports total outage from outside.

**AI said** (confidence: `low`)  
Insufficient evidence to identify a specific root cause from the supplied output. No known fault signature matched.

**Evidence the AI cited.**  
> The supplied show output does not contain a line this engine can tie to a specific fault. Reported honestly rather than guessing.

**Evidence grounding check.** FAILED - the citation did not overlap the supplied capture - 0/13 distinctive terms in the model's evidence field also appear in the supplied show output (0% overlap; threshold 30%).

**Why it was not accepted.**  
The assistant abstained, which is a real improvement on its earlier behaviour: it previously misdiagnosed this as a missing `ip nat inside` / `ip nat outside` designation, purely because the filtered capture (`| include ip nat inside source static`) could not have shown those lines. Both the assistant and the deterministic checker now recognise that absence in a narrowly-filtered view is not evidence, and report inconclusive rather than guessing. That is the right instinct. The remaining gap is that neither compares the two static entries against each other to spot the shared outside port, which is visible in two lines of output. Edited.

**Correct diagnosis.**  
Two static NAT entries map different inside hosts to the same outside address/port pair (203.0.113.1:80). The second cannot coexist with the first, so one of the two servers is unreachable from outside.

**Recommended fix (a recommendation only - nothing was applied).**  
Remove the conflicting static NAT entry and re-map the second server to a different outside port (or a different outside address).

**Verification.** `show ip nat translations` -> Each inside server has its own unambiguous outside address/port pair.

**Verification status.** Not verified

---

## What this tells us about where the assistant is weak

Corrections by fault category:

- **ACL**: 4
- **DNS**: 2
- **NAT**: 2
- **DHCP**: 1
- **Routing**: 1

In 6 of these cases (C011, C013, C014, C021, C024, C027) the diagnosis also failed the evidence-grounding check - the cited evidence did not overlap the supplied capture. That signal is available *before* a human reads the answer, and it is the cheapest available warning that a diagnosis should not be trusted.

## Operating rule

NetSage AI is an assistant, not an autonomous administrator. It never executes configuration. It proposes a root cause, cites the evidence it used, names the next command, and lists fix steps - and a named person accepts, edits or rejects that before anything is treated as resolved.
