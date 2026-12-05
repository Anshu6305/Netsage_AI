# Limitations

Written to be read by someone deciding whether to trust this project, not to
sell it.

## Data

- ⚠️ **One case in 33 is a verified real capture.** `PT-DHCP-001` was built and
  broken in a real Packet Tracer session with screenshots. The other 32 were
  authored: 27 are reproducible in Packet Tracer, 5 explicitly are not. See
  `docs/PACKET_TRACER.md`.
- ⚠️ **Even the verified case is transcribed, not exported.** Its command output
  was typed out from screenshots of the session. The screenshots ship with the
  case so every line can be checked, but that is one manual step between the
  device and the dataset.
- ⚠️ **Two of the verified case's screenshots show a different application.**
  Screenshots 10 and 11 came from an earlier NetSage build that is not in this
  repository. They record the expected verdict, not the current app's behaviour.
  The manifest says so.
- ⚠️ **No `.pkt` files exist and none can be generated.** Packet Tracer's save
  format is proprietary and writable only by the application.
- ⚠️ **33 cases is small.** Four per category is enough to demonstrate coverage,
  not enough to draw statistical conclusions from. A per-category agreement
  figure over four cases moves 25 points if one case flips.
- ⚠️ **Authored captures are tidier than real ones.** The parsers have not been
  tested against line-wrapping quirks, mixed IOS versions, truncated output or
  terminal noise. The one real capture parsed cleanly, which is encouraging and
  not evidence.

## The AI layer

- ⚠️ **No live-model results exist in this repository.** `NETSAGE_PROVIDER=mock`
  runs a deterministic keyword-and-rule engine (`app/ai/mock_engine.py`), not a
  language model. The OpenAI and Anthropic integrations are implemented, wired
  to environment variables and covered by tests, but **have never been
  executed** — no API key was available where this was built. Every figure here
  came from the mock engine and is labelled MOCK.
- ⚠️ **The mock engine is not a model and is weaker than one.** It matches
  hand-written fault signatures and abstains on anything outside them. That is
  honest, but it is not the behaviour a model would show, and its 67% agreement
  figure says nothing about what a real model would score.
- ⚠️ **Live model results will vary between runs**, even at temperature 0. Any
  figure from a live run is a snapshot, not a constant.
- ⚠️ **Evidence grounding is a heuristic.** It measures term overlap between the
  model's `evidence` field and the supplied capture. It catches a model citing
  evidence from a different case. It cannot catch a model quoting a real line
  and drawing the wrong conclusion from it — which is exactly what happens in
  case C022, and why a human still has to read the answer.

## Grading and evaluation

- ⚠️ **The grader is keyword-based, not semantic.** It reduces the AI's root
  cause and the expected fault to concept keys and compares the sets. A correct
  diagnosis phrased in vocabulary the grader does not know is marked PARTIAL or
  UNGRADEABLE. Case C032 is a live example: the grader proposes Edited and the
  written review overrules it as Accepted.
- ⚠️ **"AI first-pass agreement" is not accuracy.** It measures agreement with
  the dataset's answer key, as judged by that grader. Not clinical correctness,
  and not agreement with a human.
- ⚠️ **Abstentions are counted separately.** 7 of 33 diagnoses in the current
  run declared insufficient evidence rather than guessing. An engine that
  abstains often can show a respectable agreement rate while resolving little.
  Read the abstention rate alongside it.

## Human review

- ⚠️ **The decisions were confirmed in one batch, not typed case by case.** All
  33 cases now carry `human` decisions, recorded by Anshuman Routray, Tanisha
  Behura and Adyasha Pattanaik and split round-robin across the case list, 11
  each. Each decision adopts a staged analysis — 12 written by an AI assistant,
  21 from keyword triage — as that named reviewer's own. The requirement's "at
  least 5 human-corrected cases" is met (10 corrections: 6 Edited, 4 Rejected).
  What a reader should know is that the *reasoning* under each decision
  originated with a machine and was adopted, not composed, by the reviewer. The
  reviewer_notes field records that explicitly, per entry.
- ⚠️ **`assistant-review` is not human review.** An AI assistant wrote those
  analyses. They are better preparation than keyword triage, and they are still
  a machine's opinion of a machine.
- ⚠️ **Human review is only as good as the person doing it.** The system enforces
  that a decision names a reviewer and that an Edit or Reject carries a reason.
  It cannot enforce that the reason is a good one.

## The rule checker

- ⚠️ **Thirteen fault families, not all of them.** Six required by the brief plus
  seven added. Zero findings is not a clean bill of health, and the checker
  reports SKIPPED rather than PASS wherever the evidence needed was absent.
- ⚠️ **Parsing is regex-based.** It handles the command output formats it was
  written for. An unfamiliar format is silently skipped rather than misparsed —
  the safer failure, but still a failure.
- ⚠️ **`missing_route` needs a declared baseline.** It can only report a missing
  route where the case declares `expected_routes`; otherwise it reports SKIPPED.
- ⚠️ **Filtered captures limit what can be concluded.** `show running-config |
  include ip nat inside source static` cannot show `ip nat inside` interface
  lines, so the NAT designation check reports SKIPPED rather than guessing. This
  is correct, and it means some real faults go undetected when the evidence
  supplied is too narrow.

## Scope

- ⚠️ **NetSage never touches a device.** No connectivity to any network
  equipment, no configuration executed, no ability to verify a fix.
  `RECOMMENDED`, `EXECUTED` and `VERIFIED` are three states and this system only
  ever sets the first; the other two record a person describing what they did.
- ⚠️ **No authentication.** The app trusts the name typed into the reviewer box.
  It is a lab and coursework tool, not a production system of record.
- ⚠️ **Review storage is a local append-only file**, safe for one user at a time.
  Concurrent reviewers on the same file are not supported.
- ⚠️ **Screenshots are shown, not read.** Uploading an image gives the reviewer
  context. NetSage diagnoses from text evidence only; it does not do OCR or
  vision.

## What would improve this most, in order

1. **Capture more real Packet Tracer sessions.** One verified case out of 33 is
   the biggest single weakness. The loader makes adding another about ten
   minutes of work per case.
2. **Run a live model.** One command with an API key turns every MOCK label into
   a real result and makes the evaluation mean something.
3. **Confirm the review decisions.** Ten corrections are staged and written up.
   Confirming them is a click each, and it is what turns a demonstrated workflow
   into demonstrated oversight.
