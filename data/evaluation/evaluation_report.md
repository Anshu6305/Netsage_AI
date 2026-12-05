# NetSage AI - Evaluation Report

> **MOCK / TEST EVALUATION.** These figures come from the offline deterministic heuristic engine (`app/ai/mock_engine.py`), not from a language model. They measure the pipeline and the rule/keyword baseline, and must not be quoted as AI accuracy.

- Run timestamp: `2026-08-30T12:03:11`
- Provider / model: `mock` / `netsage-mock-heuristic-v1`
- Grading method: automated concept-key grader (app/evaluation/grader.py); approximate, see docs/LIMITATIONS.md

## AI first-pass performance

*Agreement with the case's known-correct `expected_fault`, judged by the automated grader. This is agreement with the answer key, not with a human.*

| Metric | Value |
| --- | --- |
| Total cases | 33 |
| Gradeable cases | 33 |
| Correct on first pass | 22 |
| Partially correct | 2 |
| Incorrect | 3 |
| Abstained (declared insufficient evidence) | 6 |
| Ungradeable by the automated grader | 0 |
| Pipeline errors | 0 |
| **AI first-pass agreement** | **67%** |
| First-pass agreement incl. partial | 73% |
| Abstention rate | 18% |

## Human review outcome

| Metric | Value |
| --- | --- |
| Cases reviewed by a named human | 33 |
| Awaiting human review | 0 |
| Accepted | 23 |
| Edited | 6 |
| Rejected | 4 |
| **Human correction rate** | **30%** |

## Agreement by issue category

| Category | Correct | Partial | Incorrect | Abstained | Ungradeable |
| --- | --- | --- | --- | --- | --- |
| ACL | 0 | 0 | 2 | 2 | 0 |
| DHCP | 4 | 0 | 0 | 1 | 0 |
| DNS | 2 | 0 | 0 | 2 | 0 |
| Gateway | 4 | 0 | 0 | 0 | 0 |
| NAT | 2 | 0 | 1 | 1 | 0 |
| Routing | 3 | 1 | 0 | 0 | 0 |
| VLAN | 4 | 0 | 0 | 0 | 0 |
| Wireless | 3 | 1 | 0 | 0 | 0 |

## Agreement by severity

| Severity | Correct | Partial | Incorrect | Abstained | Ungradeable |
| --- | --- | --- | --- | --- | --- |
| Critical | 3 | 0 | 0 | 0 | 0 |
| High | 5 | 0 | 0 | 1 | 0 |
| Low | 6 | 0 | 1 | 0 | 0 |
| Medium | 8 | 2 | 2 | 5 | 0 |

## Confidence distribution

| Stated confidence | Cases | Correct | Partial | Incorrect | Abstained |
| --- | --- | --- | --- | --- | --- |
| high | 17 | 14 | 2 | 1 | 0 |
| low | 6 | 0 | 0 | 0 | 6 |
| medium | 10 | 8 | 0 | 2 | 0 |

## Dataset provenance

*What the evaluation was run against.*

| Tier | Cases |
| --- | --- |
| `reproducible_lab_scenario` | 27 |
| `synthetic_evaluation` | 5 |
| `verified_packet_tracer` | 1 |

Only `verified_packet_tracer` cases come from a real captured session.

## Fix lifecycle

*NetSage only ever produces RECOMMENDED.*

| State | Cases |
| --- | --- |
| RECOMMENDED | 33 |

NetSage only ever sets RECOMMENDED. EXECUTED and VERIFIED are recorded by a person describing what they did on a device.


## Evidence grounding

*Does the diagnosis's `evidence` field actually quote the supplied capture? Heuristic term-overlap check, see `app/ai/schema.py`.*

- Grounded: 27
- Not grounded: 6
- Not assessable: 0

## Per-case detail

| Case | Category | Verdict | Confidence | Grounded | Human review |
| --- | --- | --- | --- | --- | --- |
| PT-DHCP-001 | DHCP | CORRECT | high | yes | Accepted (Adyasha Pattanaik) |
| C001 | VLAN | CORRECT | high | yes | Accepted (Anshuman Routray) |
| C002 | VLAN | CORRECT | high | yes | Accepted (Tanisha Behura) |
| C003 | VLAN | CORRECT | medium | yes | Accepted (Adyasha Pattanaik) |
| C004 | VLAN | CORRECT | high | yes | Accepted (Anshuman Routray) |
| C005 | Gateway | CORRECT | high | yes | Accepted (Tanisha Behura) |
| C006 | Gateway | CORRECT | high | yes | Accepted (Adyasha Pattanaik) |
| C007 | Gateway | CORRECT | high | yes | Accepted (Anshuman Routray) |
| C008 | Gateway | CORRECT | medium | yes | Accepted (Tanisha Behura) |
| C009 | DHCP | CORRECT | high | yes | Accepted (Adyasha Pattanaik) |
| C010 | DHCP | CORRECT | high | yes | Accepted (Anshuman Routray) |
| C011 | DHCP | ABSTAINED | low | no | Edited (Tanisha Behura) |
| C012 | DHCP | CORRECT | high | yes | Accepted (Adyasha Pattanaik) |
| C013 | DNS | ABSTAINED | low | no | Rejected (Anshuman Routray) |
| C014 | DNS | ABSTAINED | low | no | Edited (Tanisha Behura) |
| C015 | DNS | CORRECT | medium | yes | Accepted (Adyasha Pattanaik) |
| C016 | DNS | CORRECT | medium | yes | Accepted (Anshuman Routray) |
| C017 | Routing | CORRECT | high | yes | Accepted (Tanisha Behura) |
| C018 | Routing | PARTIAL | high | yes | Edited (Adyasha Pattanaik) |
| C019 | Routing | CORRECT | medium | yes | Accepted (Anshuman Routray) |
| C020 | Routing | CORRECT | medium | yes | Accepted (Tanisha Behura) |
| C021 | ACL | ABSTAINED | low | no | Edited (Adyasha Pattanaik) |
| C022 | ACL | INCORRECT | high | yes | Rejected (Anshuman Routray) |
| C023 | ACL | INCORRECT | medium | yes | Rejected (Tanisha Behura) |
| C024 | ACL | ABSTAINED | low | no | Edited (Adyasha Pattanaik) |
| C025 | NAT | CORRECT | high | yes | Accepted (Anshuman Routray) |
| C026 | NAT | INCORRECT | medium | yes | Rejected (Tanisha Behura) |
| C027 | NAT | ABSTAINED | low | no | Edited (Adyasha Pattanaik) |
| C028 | NAT | CORRECT | medium | yes | Accepted (Anshuman Routray) |
| C029 | Wireless | CORRECT | high | yes | Accepted (Tanisha Behura) |
| C030 | Wireless | CORRECT | medium | yes | Accepted (Adyasha Pattanaik) |
| C031 | Wireless | CORRECT | high | yes | Accepted (Anshuman Routray) |
| C032 | Wireless | PARTIAL | high | yes | Accepted (Tanisha Behura) |
