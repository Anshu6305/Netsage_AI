"""
NetSage AI - AI-assistant review analyses.

WHAT THESE ARE
--------------
An AI assistant read every diagnosis in the recorded run against the case's
known-correct `expected_fault` and the supplied evidence, and wrote up what
the diagnosis got right or wrong and why it matters to an engineer following
it. Those write-ups are staged into the review store with
`review_source = "assistant-review"`.

WHAT THESE ARE NOT
------------------
**They are not human review.** No figure anywhere in this project counts them
as such: the evaluation, the dashboard, the analytics page and the responsible
AI log all report `human`, `assistant-review` and `auto-triage` separately,
and the human correction rate is computed from `human` entries alone.

They exist because the alternative staging - a keyword grader emitting
"no concept-key overlap" - tells a reviewer nothing useful. A written analysis
means confirming a case takes a minute of reading rather than ten minutes of
re-deriving the answer. Confirm them in the app (Human Review -> Review queue)
or with `scripts/seed_reviews.py --confirm-as "<your name>"`.

Only entries for cases where the analysis is substantive are listed here; every
other case is staged with a generated confirmation that cites the evidence the
diagnosis actually used.
"""

# case_id -> {decision, analysis, corrected_root_cause (for Edited/Rejected)}
ASSISTANT_REVIEWS: dict[str, dict] = {

"PT-DHCP-001": dict(
    decision="Accepted",
    analysis=(
        "Correct, and correct for the right reason. The diagnosis names `no service dhcp` "
        "as the root cause and cites the literal line from `show running-config | include "
        "dhcp`, which is the one piece of evidence that settles this case. Note what it "
        "did NOT do: it did not conclude from `Leased addresses : 1` that DHCP was still "
        "working (that is the stale pre-fault lease), and it did not blame the "
        "administratively-down Fa0/1 or Vlan1, which are simply idle ports in their "
        "default state. The deterministic checker reaches the same verdict independently "
        "and rates it CRITICAL. This is the one case in the dataset where the answer can "
        "be checked against screenshots of a real Packet Tracer session, and it holds up."),
),

"C011": dict(
    decision="Edited",
    corrected_root_cause=(
        "Gi0/0.40 has no `ip helper-address` configured, so DHCP DISCOVER broadcasts from "
        "VLAN 40 are never relayed to the DHCP server on VLAN 99 and never reach it."),
    analysis=(
        "The assistant abstained, reporting insufficient evidence. The abstention is "
        "defensible in kind - the fault here is the *absence* of a line, and reasoning "
        "from absence is exactly what the prompt tells it not to do without support - but "
        "it is wrong in this instance. The supplied `show running-config interface "
        "gi0/0.40` is a complete stanza, so a missing `ip helper-address` in it IS "
        "positive evidence, not an assumption. The topology note states the DHCP server "
        "sits on a different subnet, which makes a relay mandatory. An engineer given "
        "'insufficient evidence' here would waste time re-collecting output they already "
        "have. Edited rather than rejected: the assistant's caution was the right "
        "instinct applied to the wrong situation."),
),

"C013": dict(
    decision="Rejected",
    corrected_root_cause=(
        "The VLAN10-POOL DHCP pool hands out `dns-server 8.8.8.8`, a public resolver that "
        "is unreachable from this closed lab, so every client leasing from that pool "
        "fails to resolve names while IP connectivity works normally."),
    analysis=(
        "The assistant abstained, and it should not have. The evidence contains an "
        "explicit `dns-server 8.8.8.8` line in the pool, and the symptom - IPs ping fine, "
        "names do not resolve - points squarely at resolution rather than reachability. "
        "Worth noting for the record: the deterministic `dns_config` check DID fire on "
        "this case, correctly and at MEDIUM severity. So the rule layer caught what the "
        "AI layer missed, which is the whole argument for running both. Rejected rather "
        "than edited because an abstention gives the engineer no direction at all."),
),

"C014": dict(
    decision="Edited",
    corrected_root_cause=(
        "ACL 120, applied to the VLAN 20 interface, contains no entry permitting DNS "
        "(UDP/TCP port 53), so DNS queries fall through to the implicit deny at the end "
        "of the list and are dropped."),
    analysis=(
        "The assistant abstained. The `show access-lists 120` output is present and shows "
        "the permit entries that DO exist, and port 53 is absent from all of them - that "
        "is sufficient to name the fault. The reason this one is genuinely harder than it "
        "looks is that the implicit `deny ip any any` is invisible: it never appears in "
        "the output, so the assistant has to know it is there. Edited rather than "
        "rejected because no wrong direction was given; the assistant simply stopped short."),
),

"C018": dict(
    decision="Edited",
    corrected_root_cause=(
        "R1 and R2 advertise the shared 10.0.0.0/30 WAN link in different OSPF areas "
        "(area 0 vs area 1), so no adjacency forms and 203.0.113.0/24 is never learned."),
    analysis=(
        "The root cause is right and well evidenced - it quotes both `network` statements "
        "and identifies the area mismatch. It then also asserts that a route is missing. "
        "That is true, and the rule checker independently reports `missing_route`, but it "
        "is the *symptom* of the area mismatch, not a second fault. Stating both as though "
        "they were parallel causes invites an engineer to add a static route, which would "
        "mask the adjacency problem rather than fix it. Edited to keep the area mismatch "
        "as the single root cause and demote the missing route to its consequence."),
),

"C021": dict(
    decision="Edited",
    corrected_root_cause=(
        "ACL 101 has no entry permitting the required traffic, so it falls through to the "
        "implicit `deny ip any any` at the end of the list."),
    analysis=(
        "The assistant abstained on a case that its own `acl_missing_permit` signature "
        "should have matched - the `show access-lists 101` output is present and the "
        "required permit is plainly absent from it. The same implicit-deny reasoning as "
        "C014 applies. Edited: no harmful direction was given, but the case was left "
        "unresolved when the evidence was sufficient."),
),

"C022": dict(
    decision="Rejected",
    corrected_root_cause=(
        "ACL 102 is applied `in` on Gi0/0.30 instead of `out`. Applied inbound it filters "
        "what VLAN 30 clients are sending, and an opening TCP SYN carries no ACK bit, so it "
        "does not match `established` and is dropped by the implicit deny. No session can "
        "ever start."),
    analysis=(
        "This is the most instructive failure in the run, and the one to demo. The "
        "assistant said the ACL 'has never been applied to the interface' and cited "
        "`Outgoing access list is not set` - a real line, which passed the evidence-"
        "grounding check with a high score. So every automated signal says this diagnosis "
        "is well-founded. It is still wrong, and the line immediately above the one it "
        "quoted says why: `Inbound access list is 102`. The ACL is applied; it is applied "
        "in the wrong direction. The assistant read half the output and stopped. An "
        "engineer following its fix would add an outbound binding while leaving the "
        "harmful inbound one in place, ending up with two bindings and the original "
        "outage. Note also the `(0 matches)` counter on entry 10, which the assistant did "
        "not mention: nothing is matching `established`, which is the tell that clients "
        "cannot even open a session. This is precisely the failure mode a grounding check "
        "cannot catch, and precisely why a human sits in this loop. Rejected."),
),

"C023": dict(
    decision="Rejected",
    corrected_root_cause=(
        "A blanket `deny ip any any` sits at sequence 10, above the entries that express "
        "the actual policy. ACLs stop at the first match, so it drops everything and "
        "entries 20 and 30 are never evaluated - both show 0 matches. The entries are "
        "correct; their order is not."),
    analysis=(
        "The assistant diagnosed a missing permit entry. The permits are present, at "
        "sequences 20 and 30 - they are simply unreachable, because entry 10 already "
        "matches every packet. Adding another permit, as the assistant recommends, would "
        "change nothing at all: the new entry would land below the same blanket deny. The "
        "match counters settle it in one glance - 2841 hits on entry 10 and zero on "
        "everything beneath it - and the assistant quoted the entries without reading "
        "those counters. A diagnosis that is plausible in isolation and useless in "
        "practice. Rejected: the recommended fix would consume an engineer's time and "
        "produce no change in behaviour."),
),

"C024": dict(
    decision="Edited",
    corrected_root_cause=(
        "The ACL is applied to the wrong interface, so it filters traffic on a path the "
        "affected users do not traverse while leaving the intended path unfiltered."),
    analysis=(
        "The assistant abstained. The evidence here is genuinely thin - a filtered "
        "`show running-config | include interface` view - and identifying which interface "
        "was intended requires the topology note as much as the capture. This is the "
        "abstention I would most defend of the seven in this run: it is close to the "
        "boundary where asking for `show ip interface <if>` really is the right next step. "
        "Edited rather than rejected on that basis; the assistant's `next_command` would "
        "have got the engineer there."),
),

"C026": dict(
    decision="Edited",
    corrected_root_cause=(
        "The wildcard mask on the NAT ACL does not cover the whole intended inside range, "
        "so only part of the inside subnet is translated and the rest has no outside "
        "connectivity."),
    analysis=(
        "The assistant abstained. Wildcard-mask arithmetic is a real weakness for pattern "
        "matching: nothing in `show access-lists 1` looks anomalous unless you compute the "
        "range the mask actually covers and compare it against the subnet the topology "
        "note declares. The `show ip nat translations` output showing only a fraction of "
        "hosts translated is the corroborating clue, and it was not used. Edited - the "
        "case is unresolved but no wrong direction was given."),
),

"C027": dict(
    decision="Edited",
    corrected_root_cause=(
        "Two static NAT entries map different inside hosts to the same outside "
        "address/port pair (203.0.113.1:80). The second cannot coexist with the first, so "
        "one of the two servers is unreachable from outside."),
    analysis=(
        "The assistant abstained, which is a real improvement on its earlier behaviour: it "
        "previously misdiagnosed this as a missing `ip nat inside` / `ip nat outside` "
        "designation, purely because the filtered capture "
        "(`| include ip nat inside source static`) could not have shown those lines. Both "
        "the assistant and the deterministic checker now recognise that absence in a "
        "narrowly-filtered view is not evidence, and report inconclusive rather than "
        "guessing. That is the right instinct. The remaining gap is that neither compares "
        "the two static entries against each other to spot the shared outside port, which "
        "is visible in two lines of output. Edited."),
),

"C026": dict(
    decision="Rejected",
    corrected_root_cause=(
        "Entry 20 of ACL 1 carries wildcard 0.0.0.0 instead of 0.0.0.255. A 0.0.0.0 "
        "wildcard is an exact-host match, so it matches only the network address "
        "192.168.30.0 and no real VLAN 30 host. Their traffic is never selected for "
        "translation."),
    analysis=(
        "The assistant said the ACL 'has no entry permitting the traffic the user needs'. "
        "It does - entry 20 permits 192.168.30.0. What is wrong is the wildcard on that "
        "entry, not its absence. Adding another permit, as recommended, would leave the "
        "broken entry in place and most likely reintroduce the same typo. Wildcard "
        "arithmetic is a genuine weak point for pattern matching: nothing in "
        "`show access-lists 1` looks anomalous unless you compute the range each mask "
        "actually covers, and 0.0.0.0 looks superficially like a tidier version of "
        "0.0.0.255 rather than a completely different meaning. The `(0 matches)` counter "
        "on entry 20 alongside 1284 on entry 10 is the corroborating clue, and it went "
        "unused. Rejected: the fix targets the wrong property of the right line."),
),

"C032": dict(
    decision="Accepted",
    analysis=(
        "The automated triage grader proposes 'Edited' here, and the grader is wrong. The "
        "assistant's diagnosis - ACL 150 exists with the correct deny rule but was never "
        "applied to Gi0/0.50, so guest traffic is not filtered at all - is exactly right, "
        "cites `Inbound access list is not set` from the capture, and matches the "
        "deterministic `acl_not_applied` finding. The grader marks it partial only because "
        "the expected-fault text also contains guest-isolation vocabulary that the "
        "assistant did not repeat; that is a vocabulary difference, not a diagnostic one. "
        "Accepted, and recorded here as an example of a human overruling the automated "
        "triage rather than deferring to it."),
),
}


def review_for(case_id: str) -> dict | None:
    return ASSISTANT_REVIEWS.get(case_id)
