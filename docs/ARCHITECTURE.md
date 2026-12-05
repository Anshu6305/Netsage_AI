# Architecture

## The pipeline

```
                    data/cases.csv  ·  or evidence pasted into the app
                                        |
                                        v
                        +-------------------------------+
                        |  1. EVIDENCE PREPARATION      |
                        |  services/evidence_service.py |
                        |  rules/parsers.py             |
                        |  raw `show` text -> Snapshot  |
                        +---------------+---------------+
                                        |
                                        v
                        +-------------------------------+
                        |  2. DETERMINISTIC CHECKS      |
                        |  rules/checks.py  (the six)   |
                        |  rules/protocol_checks.py (7) |
                        |  no AI anywhere in this step  |
                        |  -> FAIL / PASS / SKIPPED     |
                        +---------------+---------------+
                                        |
                findings are handed to the model as corroborating evidence
                                        |
                                        v
                        +-------------------------------+
                        |  3. AI DIAGNOSIS              |
                        |  ai/providers.py              |
                        |  openai | anthropic | mock    |
                        |  prompt: prompts/diagnose_... |
                        +---------------+---------------+
                                        |
                                        v
                        +-------------------------------+
                        |  4. STRUCTURED JSON           |
                        |  ai/schema.py                 |
                        |  extract -> validate -> repair|
                        |  missing field => warning,    |
                        |  never an invented value      |
                        +---------------+---------------+
                                        |
                                        v
                        +-------------------------------+
                        |  5. EVIDENCE GROUNDING        |
                        |  does the cited evidence      |
                        |  appear in THIS capture?      |
                        +---------------+---------------+
                                        |
                                        v
                        +===============================+
                        |  6. HUMAN REVIEW  (required)  |
                        |  review/store.py              |
                        |  Accept | Edit | Reject       |
                        |  named reviewer + reason      |
                        +===============+===============+
                                        |
                                        v
                        +-------------------------------+
                        |  7. FIX RECOMMENDATION        |
                        |  RECOMMENDED != EXECUTED      |
                        |              != VERIFIED      |
                        +---------------+---------------+
                                        |
                                        v
                        +-------------------------------+
                        |  8. VERIFICATION              |
                        |  command + expected result,   |
                        |  what the human observed      |
                        +---------------+---------------+
                                        |
                                        v
                        +-------------------------------+
                        |  9. ANALYTICS                 |
                        |  services/analytics_service   |
                        |  -> app page + Excel workbook |
                        +-------------------------------+
```

Steps 1–5 are automatic. Step 6 is a hard gate: nothing is treated as resolved
until a named person records a decision. Steps 7–8 record what a human did; the
system itself never touches a device.

## Layers

```
  Streamlit pages          describe screens. No business logic at all.
        |                  app/frontend/streamlit_app.py + pages/
        v
  Service layer            every decision the UI makes goes through here.
        |                  app/services/
        v
  Domain modules           parsing, rules, AI, review, evaluation.
        |                  app/rules/  app/ai/  app/review/  app/evaluation/
        v
  Data + artefacts         dataset, runs, findings, review store, dashboard.
                           data/  rule_checker/  human_review/  dashboard/
```

Because the pages hold no logic, the entire application is exercisable without a
browser — `tests/test_services.py` does exactly that.

## Layout

```
NetSage_AI/
├── app/
│   ├── config.py              paths + env; nothing else hardcodes a path
│   ├── ai/
│   │   ├── providers.py       AIProvider ABC + OpenAI / Anthropic / Mock
│   │   ├── mock_engine.py     offline heuristic engine (labelled MOCK)
│   │   ├── prompt.py          loads prompts/diagnose_prompt.md at runtime
│   │   ├── schema.py          JSON extraction, validation, grounding check
│   │   └── pipeline.py        orchestration (the diagram above)
│   ├── rules/
│   │   ├── parsers.py         Cisco `show` output -> Snapshot
│   │   ├── checks.py          the six the brief requires (a closed list)
│   │   └── protocol_checks.py seven more: DHCP service/pool, trunk, ACL,
│   │                          NAT designation, NAT interface, DNS
│   ├── review/store.py        append-only review persistence, 3 source tiers
│   ├── evaluation/
│   │   ├── grader.py          concept-key triage grader
│   │   └── evaluate.py        metrics + markdown report
│   ├── services/              THE SERVICE LAYER
│   │   ├── case_service.py        load, search, describe, provenance
│   │   ├── evidence_service.py    normalise, inspect, locate screenshots
│   │   ├── diagnosis_service.py   rules-only and full runs, provider status
│   │   ├── review_service.py      decisions, confirmation, fix lifecycle
│   │   └── analytics_service.py   every number the app and the workbook show
│   └── frontend/
│       ├── streamlit_app.py   entry point (Overview)
│       ├── _ui.py             shared widgets; still no business logic
│       └── pages/
│           ├── 1_Diagnose.py
│           ├── 2_Human_Review.py
│           ├── 3_Verification.py
│           ├── 4_Analytics.py
│           ├── 5_Case_Library.py
│           └── 6_About.py
├── data/
│   ├── case_source.json       authored case content
│   ├── case_enrichment.py     fix/verify metadata, extra evidence, provenance
│   ├── assistant_reviews.py   written review analyses (staged, not human)
│   ├── real_case_loader.py    turns a real-lab folder into a dataset row
│   ├── build_cases.py         merges all of the above -> the artefacts below
│   ├── cases.csv / .json      THE dataset (33 cases)
│   ├── real_lab_cases/        verified captures
│   │   └── PT-DHCP-001/       metadata, evidence, lab spec, 12 screenshots
│   ├── reproducible_labs/     one 6-file lab specification per case
│   ├── show_outputs/          one evidence file per case
│   ├── snapshots/             parsed snapshots + the healthy control case
│   ├── runs/                  recorded diagnosis runs
│   └── evaluation/            computed metrics + report
├── prompts/                   diagnose_prompt.md, case_intake_helper.md
├── rule_checker/              generated report + findings.json
├── ai_diagnosis/              generated flat export of the last run
├── human_review/              review_store.jsonl, review_log.csv,
│                              responsible_ai_log.md
├── dashboard/                 NetSage_AI_Dashboard.xlsx  (7 sheets)
├── scripts/                   every generated artefact has a script
├── tests/                     12 files, 276 tests
└── docs/                      architecture, limitations, provenance
```

## Design decisions worth knowing

**The prompt lives in Markdown, not in Python.** `app/ai/prompt.py` reads the
fenced block out of `prompts/diagnose_prompt.md` at runtime. The file a reviewer
reads is the prompt the code sends; they cannot drift apart, and a test fails if
the required JSON keys disappear from it.

**Rule findings go into the prompt.** The deterministic checks run first and are
handed to the model as corroborating evidence, with an explicit note that they
cover a fixed set of families so their absence proves nothing. The cheap
reliable signal informs the expensive unreliable one.

**The mandatory six are a closed list.** `MANDATORY_CHECK_NAMES` is asserted
verbatim by a test. The extension set may grow; that list may not shrink.

**`SKIPPED` is a first-class verdict.** A check with no evidence to work with
says so. Reporting PASS would make a missing `show` command look like health.

**A finding is only reported when the evidence could support it.** A NAT capture
filtered with `| include ip nat inside source static` cannot show the
`ip nat inside` interface lines, so their absence proves nothing and the check
reports SKIPPED. Absence of evidence is only evidence of absence when the
command that produced the capture would have shown the thing.

**Idle interfaces are not faults.** An unaddressed interface that is
administratively down is in its factory state. Reporting each one buries the
interface that matters — on the real PT-DHCP-001 capture it would have turned
one finding into three.

**Validation warns, it does not invent.** A missing field becomes a warning plus
an explicit `(not provided by the model)` marker. An unrecognised confidence
becomes `low`, so the case gets more human attention rather than less.

**The mock engine never sees `expected_fault`.** It receives only what a model
receives. A test plants a sentinel string in the answer key and asserts it
cannot appear in the output. An engine that peeked would make every evaluation
number meaningless.

**Review storage is append-only.** Changing your mind writes a second entry; the
first survives. `current_reviews()` returns the latest per case, `history_for()`
the whole trail.

**Three review tiers, kept strictly apart.** `human`, `assistant-review` and
`auto-triage`. Only the first counts as human review, anywhere. A test asserts
that no staged entry names a person.

**Three fix states, kept strictly apart.** `RECOMMENDED` is all this system can
set. Advancing to `EXECUTED` or `VERIFIED` requires a named person and a written
description of what they observed.

**One source of truth for every number.** `analytics_service.per_case_table()`
produces the rows the Analytics page renders *and* the rows the Excel workbook's
Raw Data sheet is built from, so the screen and the spreadsheet cannot disagree.
