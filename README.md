# NetSage AI

**AI-assisted Cisco network troubleshooting, with mandatory human review**

Cisco AICTE Virtual Internship Program 2026 — Project 2: Applied AI + Network Troubleshooting

Team: Anshuman Routray (23052783), Tanisha Behura (2305663), Adyasha Pattanaik (2305590)

---

## 1. Project overview

Give NetSage AI a symptom, a topology note and Cisco `show` command output. It:

1. normalises the evidence and parses it into a structured snapshot
2. runs **13 deterministic Python checks** over it — no AI involved at any point
3. asks an AI model for a diagnosis, handing it those findings as corroboration
4. forces the answer into a validated JSON schema
5. checks that the evidence the model *cited* actually appears in your capture
6. presents a root cause, OSI layer, confidence, evidence, the next command and fix steps
7. **stops**, and waits for a named person to Accept, Edit or Reject
8. tracks the fix as `RECOMMENDED` → `EXECUTED` → `VERIFIED`, three separate states

It has no connectivity to any network device. It cannot execute configuration,
and it never claims to have.

## 2. Problem statement

> Build an AI troubleshooting helper with human review. Create an AI-assisted
> troubleshooter for Packet Tracer / lab network problems that reads symptoms,
> topology notes and `show` command outputs; suggests a likely root cause;
> identifies the OSI layer; provides confidence; references actual evidence;
> recommends the next command; provides evidence-backed fix steps; and requires
> human review before the diagnosis or fix is accepted.

Requirement-by-requirement mapping with the test that proves each one:
**[`COMPLIANCE.md`](COMPLIANCE.md)**.

## 3. Features

- **33 troubleshooting cases** across all 8 required fault categories
- **One verified real Packet Tracer case** (`PT-DHCP-001`) with 12 screenshots of the session
- **Three honest provenance tiers** — verified / reproducible / synthetic
- **A reproducible lab specification for every case** — topology, config, fault, verification
- **13 deterministic rule checks** — the 6 the brief requires, plus 7 protocol checks
- **Real AI inference** with an OpenAI / Anthropic / Mock provider abstraction
- **Evidence grounding** — is the model's citation actually in your capture?
- **A 7-page working frontend** — Diagnose, Human Review, Verification, Analytics, Case Library, About
- **Enforced human review** — named reviewer, recorded reason, append-only audit trail
- **A fix lifecycle that cannot lie** — RECOMMENDED, EXECUTED and VERIFIED are distinct
- **A 7-sheet Excel dashboard** with live formulas over the same data the app shows
- **276 tests**, including the real Packet Tracer case and every frontend page

## 4. Architecture

```
Case input  (dataset case, or evidence you paste / upload)
    |
    v  Evidence preparation        app/services/evidence_service.py
    |                              app/rules/parsers.py
    v  Deterministic rule checks   app/rules/checks.py           (mandatory six)
    |                              app/rules/protocol_checks.py  (extension set)
    |                              -> FAIL / PASS / SKIPPED, no AI involved
    v  AI diagnosis                app/ai/providers.py   OpenAI | Anthropic | Mock
    |                              app/ai/prompt.py      prompts/diagnose_prompt.md
    v  Structured JSON             app/ai/schema.py      extract -> validate -> repair
    v  Evidence grounding          does the citation appear in YOUR capture?
    |
    v  HUMAN REVIEW  (required)    app/review/store.py   Accept | Edit | Reject
    v  Fix recommendation          RECOMMENDED != EXECUTED != VERIFIED
    v  Verification                what a person did, and what they observed
    v  Analytics + dashboard       app/services/analytics_service.py
```

The Streamlit pages contain **no business logic**. Everything goes through
`app/services/`, which is why the whole application is testable without a
browser. Full detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 5. Folder structure

```
NetSage_AI/
├── app/
│   ├── config.py                 paths + env; nothing else hardcodes a path
│   ├── ai/                       providers, prompt, schema, pipeline, mock engine
│   ├── rules/                    parsers, mandatory checks, protocol checks
│   ├── review/store.py           append-only review persistence
│   ├── evaluation/               grader + metrics
│   ├── services/                 THE SERVICE LAYER (case, evidence, diagnosis,
│   │                             review, analytics)
│   └── frontend/
│       ├── streamlit_app.py      entry point (Overview)
│       ├── _ui.py                shared widgets, no logic
│       └── pages/                Diagnose · Human Review · Verification ·
│                                 Analytics · Case Library · About
├── data/
│   ├── cases.csv / cases.json    THE dataset (33 cases)
│   ├── real_lab_cases/           verified captures — PT-DHCP-001 + screenshots
│   ├── reproducible_labs/        one lab spec folder per case
│   ├── show_outputs/             one evidence file per case
│   ├── snapshots/                parsed snapshots + the healthy control case
│   ├── runs/                     recorded diagnosis runs
│   └── evaluation/               computed metrics + report
├── prompts/                      diagnose_prompt.md, case_intake_helper.md
├── rule_checker/                 generated report + findings.json
├── ai_diagnosis/                 generated flat export of the last run
├── human_review/                 review_store.jsonl, review_log.csv,
│                                 responsible_ai_log.md
├── dashboard/                    NetSage_AI_Dashboard.xlsx
├── scripts/                      every generated artefact has a script
├── tests/                        12 test files, 276 tests
├── docs/                         architecture, limitations, provenance
├── COMPLIANCE.md  DEMO_GUIDE.md  README.md
└── requirements.txt  .env.example  .gitignore  pytest.ini
```

## 6. Installation

```bash
git clone <your-repo-url>
cd NetSage_AI
python3 -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Python 3.10+. `openai` and `anthropic` are optional — the project runs
end-to-end without either.

## 7. Environment variables

```bash
cp .env.example .env
```

| Variable | Meaning |
| --- | --- |
| `NETSAGE_PROVIDER` | `mock` (default), `openai`, or `anthropic` |
| `NETSAGE_MODEL` | model name; blank uses the provider default |
| `NETSAGE_TEMPERATURE` | default `0.0` — low is strongly recommended for diagnosis |
| `NETSAGE_TIMEOUT` | per-request timeout in seconds |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | only for the provider you use |

`.env` is git-ignored. No key appears anywhere in source, and a test fails the
build if one ever does. A missing key raises a clear error rather than silently
falling back to mock output.

## 8. Running the frontend

```bash
streamlit run app/frontend/streamlit_app.py
```

Then: **Diagnose** → the picker defaults to `PT-DHCP-001` → **Run rule checks**
→ **Run AI diagnosis** → **Human Review** → **Verification** → **Analytics**.

Rebuild every generated artefact (about five seconds on the mock provider):

```bash
python3 scripts/rebuild_all.py
```

Or step by step:

```bash
python3 data/build_cases.py                      # dataset + evidence + snapshots
python3 scripts/build_lab_specs.py               # reproducible lab specifications
python3 scripts/run_rule_checker.py              # deterministic findings
python3 scripts/run_diagnosis.py                 # AI run (uses NETSAGE_PROVIDER)
python3 scripts/seed_reviews.py                  # stage review proposals
python3 scripts/run_evaluation.py                # metrics + report
python3 scripts/build_responsible_ai_log.py      # responsible AI log
python3 scripts/build_dashboard.py               # the spreadsheet
```

## 9. Running tests

```bash
python3 -m pytest tests/ -q                      # the whole suite
python3 -m pytest tests/ -v                      # with names
python3 -m pytest tests/test_real_packet_tracer_case.py -v   # the real case
python3 -m pytest tests/test_protocol_checks.py -v           # the 13 rule checks
python3 -m pytest tests/test_frontend.py -v                  # drives the real app
```

### What you should see

The suite **collects 276 tests on every machine**, whether or not the optional
UI dependency is present:

| Environment | Result |
| --- | --- |
| After `pip install -r requirements.txt` | `276 passed` |
| Without Streamlit installed | `237 passed, 39 skipped` |

The 39 skipped tests are `tests/test_frontend.py`, which drives the real
Streamlit app and needs Streamlit to run. They are guarded with
`pytest.mark.skipif`, not `pytest.importorskip`, **on purpose**: an
`importorskip` at module level removes a whole file from *collection*, so the
suite would report 276 tests on one machine and 237 on another and the
documented number would be meaningless. With `skipif` the tests always collect
and are reported as skipped, and a test in `test_consistency.py` fails the build
if that pattern is ever reintroduced.

If you see `237 passed, 39 skipped`, install the dependencies — Streamlit is a
required dependency of this project, not an optional extra.

### Coverage

Dataset shape and provenance · `show` output parsing · all 13 rule checks plus
two healthy control cases · the real Packet Tracer case end to end · JSON
extraction, malformed responses, missing fields, invalid confidence,
API-unavailable, insufficient evidence · review Accept/Edit/Reject and their
guard rails · the fix lifecycle · the service layer without a browser · all
seven frontend pages · and 34 cross-artefact consistency checks.

## 10. AI provider configuration

```
AIProvider (abstract)              app/ai/providers.py
 ├── OpenAIProvider                Chat Completions, JSON response format
 ├── AnthropicProvider             Messages API
 └── MockProvider                  offline deterministic heuristic engine
```

```bash
# offline, no key needed — the default
NETSAGE_PROVIDER=mock

# live models
NETSAGE_PROVIDER=openai     OPENAI_API_KEY=sk-...
NETSAGE_PROVIDER=anthropic  ANTHROPIC_API_KEY=sk-ant-...
```

The provider is also selectable in the app's sidebar, which shows whether the
matching key is present before you run anything.

**About the mock provider.** It is a deterministic rule-and-keyword engine, not
a language model, and it is labelled `MOCK / TEST MODE` everywhere it appears.
It reads only what a model would read — symptom, topology note, `show` output
and the rule findings. **It never sees `expected_fault`**, and a test plants a
sentinel string in the answer key to prove it cannot.

## 11. Dataset

**33 cases**, 4 per category and 5 for DHCP:
VLAN · Gateway · DHCP · DNS · Routing · ACL · NAT · Wireless.

Each carries: `case_id`, `category`, `severity`, `difficulty`, `osi_layer`,
`concept_tag`, `symptom`, `topology_note`, `show_output`, `expected_fault`,
`next_command`, `expected_fix`, `verification_command`, `expected_verification`,
`provenance`.

### Provenance — three tiers, applied honestly

| Tier | Cases | What it means |
| --- | --- | --- |
| 🟢 `verified_packet_tracer` | **1** | Built and broken in a real Packet Tracer session; screenshots of the capture are included |
| 🔵 `reproducible_lab_scenario` | **27** | Authored, but Packet Tracer supports the topology and the fault — a reviewer can rebuild it and confirm the evidence |
| ⚪ `synthetic_evaluation` | **5** | Authored and **not** reproducible in Packet Tracer; each says why |

A test fails the build if a case claims the verified tier without a real-lab
folder and screenshots behind it.

### Reproducibility

Every case has a lab specification in `data/reproducible_labs/<case_id>/`, in
one eight-section format: topology · initial configuration · fault injection ·
expected symptom · evidence commands · expected diagnosis · fix · verification.
Plus `topology.md`, `fault_injection.md`, `show_commands.txt`, `evidence.txt`
and `expected_result.md`.

**There are no `.pkt` files, and none can be generated.** Packet Tracer's save
format is proprietary and can only be written by the application itself.
Fabricating files with that extension would look like evidence while being
unopenable, so the limitation is documented instead:
[`docs/PACKET_TRACER.md`](docs/PACKET_TRACER.md).

## 12. Real Packet Tracer test case — `PT-DHCP-001`

The only case backed by a real captured session.

**Topology.** Cisco 1841 router (Fa0/0 = 192.168.10.1/24) → Cisco 2960-24TT
switch → PC-PT, copper straight-through throughout. The router is both gateway
and DHCP server for 192.168.10.0/24 (pool `TESTPOOL`).

**Fault.** One line: `no service dhcp`.

**Symptom.** PC0 → Desktop → IP Configuration → DHCP: `DHCP request failed.`

**Why it is a good test.** Every obvious check still passes. The interface is
up, the pool exists and is correctly sized, and `show ip dhcp pool` even reports
`Leased addresses : 1` — the stale lease from before the fault. The fault is one
line above all of that.

**What NetSage does with it.** The deterministic checker returns
`[critical] DHCP service appears to be globally disabled.` from the literal
`no service dhcp` line, with no AI involved — matching the reference run in
screenshot 10. It reports **exactly one** finding: the idle Fa0/1 and Vlan1,
which are administratively down in the same capture, are unused ports in their
default state, not the fault.

**The control.** The pre-fault capture (`evidence/router_healthy_baseline.txt`)
produces **zero** violations. A real before/after pair is the strongest evidence
in this project that the finding is real and not a parser artefact.

```
data/real_lab_cases/PT-DHCP-001/
├── README.md              the eight-section write-up
├── lab_spec.md            reproducible specification
├── metadata.json          machine-readable record, consumed by build_cases.py
├── commands.txt           the original lab instructions, unmodified
├── evidence/
│   ├── router_broken_state.txt       what NetSage diagnoses
│   ├── router_healthy_baseline.txt   the pre-fault control
│   └── switch_port_status.txt        supporting Layer 1/2 evidence
└── screenshots/           all 12 originals, renamed descriptively
    └── MANIFEST.md        original filename, timestamp and role of each
```

**Honesty notes.** The command output was *transcribed from the screenshots*,
not exported from the device — the images are included so every line can be
checked. Screenshots 10 and 11 came from an **earlier NetSage build that is not
in this repository**; they record the expected verdict, not the behaviour of the
current app.

```bash
python3 scripts/run_diagnosis.py --cases PT-DHCP-001
python3 -m pytest tests/test_real_packet_tracer_case.py -v
```

## 13. Rule checker

Deterministic Python. `app/rules/` imports nothing from `app/ai/`.

**The six the brief requires** (a closed list — a test fails if it ever shrinks):

| Check | What it catches |
| --- | --- |
| `duplicate_ip` | one address claimed twice, including two MACs in ARP |
| `wrong_mask` | host mask ≠ its VLAN gateway's mask |
| `gateway_mismatch` | wrong gateway address, or a gateway off the host's own subnet |
| `interface_down` | an in-use interface not up (idle unaddressed ports excluded) |
| `missing_vlan` | access-port VLAN absent from the database; VLAN pruned at a trunk |
| `missing_route` | an expected network absent from the routing table |

**Seven added on top:**

| Check | What it catches |
| --- | --- |
| `dhcp_service_disabled` | `no service dhcp` — **the PT-DHCP-001 fault** |
| `dhcp_pool_mismatch` | pool network ≠ the segment, off-subnet default-router, exhaustion |
| `trunk_mismatch` | native VLAN disagreement across a trunk |
| `acl_not_applied` | an ACL with rules bound to no interface |
| `nat_designation` | a NAT rule with no `ip nat inside` / `outside` marking |
| `nat_interface_reference` | a NAT rule pointing at a down or unaddressed interface |
| `dns_config` | an unreachable resolver pushed by DHCP or set statically |

Findings are structured:

```json
{
  "check": "dhcp_service_disabled",
  "status": "FAIL",
  "severity": "CRITICAL",
  "evidence": "no service dhcp",
  "message": "DHCP service appears to be globally disabled on this device …"
}
```

`SKIPPED` is a first-class verdict: a check with no evidence to work with says
so rather than reporting PASS, because a missing `show` command must not look
like a healthy network. Two control cases — one synthetic, one the real
pre-fault capture — must produce zero findings, and both do.

A finding is only reported when the evidence could actually support it. A NAT
capture filtered with `| include ip nat inside source static` cannot show the
`ip nat inside` interface lines, so their absence proves nothing, and the check
reports SKIPPED rather than guessing.

## 14. Human review

Every diagnosis is a recommendation until a named person decides.

| Outcome | Meaning | Enforced |
| --- | --- | --- |
| **Accepted** | correct as written | reviewer must be named |
| **Edited** | right direction, wrong detail | reviewer + corrected root cause + reason |
| **Rejected** | wrong; following it would mislead | reviewer + reason |

The reviewer can also correct the OSI layer and add notes. Decisions append to
`human_review/review_store.jsonl`, so changing your mind writes a second entry
and the first survives. **The AI's diagnosis is never overwritten** — the
original root cause, the correction and a derived `final_diagnosis` are stored
side by side.

### Three review tiers

| Tier | What it is | Counts as human review? |
| --- | --- | --- |
| `human` | A named person decided | **Yes** |
| `assistant-review` | An AI assistant read the diagnosis against the answer key and the evidence and wrote up what it got right or wrong, staged for a person to confirm | No |
| `auto-triage` | The automated keyword grader proposed an outcome | No |

Only `human` entries appear in any human figure, anywhere in this project.
Confirm a staged entry in the app (**Human Review → Review queue**) or with
`python3 scripts/seed_reviews.py --confirm-as "Your Name"`.

### Fix lifecycle

`RECOMMENDED` → `EXECUTED` → `VERIFIED`, with `FAILED` and `NOT_APPLIED` also
available. NetSage only ever sets the first. Advancing beyond it requires a
named person and a written description of what they observed.

## 15. Responsible AI

[`human_review/responsible_ai_log.md`](human_review/responsible_ai_log.md) is
generated — never hand-edited — from the recorded run and the review store. It
documents every case not accepted as-is: what the AI said, its confidence, the
evidence it cited, whether that evidence passed the grounding check, the
decision, the correction and why.

**Wrong answers are kept deliberately.** Deleting them would raise the headline
number and remove the evidence that oversight is doing real work.

The one to read is **C022**. The assistant said an ACL "has never been applied",
cited `Outgoing access list is 102` — a real line that passes the grounding
check — and was still wrong: that line says the ACL *is* applied, outbound,
when it needed to be inbound. Every automated signal said the diagnosis was
well-founded. That is the failure mode a grounding check cannot catch, and the
reason a human sits in this loop.

## 16. Dashboard

`dashboard/NetSage_AI_Dashboard.xlsx` — seven sheets, five charts:

| Sheet | Contents |
| --- | --- |
| **Dashboard** | headline metrics as live formulas, plus charts for category, severity, AI verdict, review outcome and provenance |
| **Raw Data** | one row per case — every summary formula reads this |
| **Evaluation** | totals, rates, agreement by category and severity, confidence distribution |
| **Human Review** | human decisions, staged tiers, correction rate, fix lifecycle |
| **Case Summary** | provenance breakdown and a per-case line |
| **Rule Checker** | findings by check and severity, plus every finding in full |
| **Notes** | provenance, terminology and what the numbers do *not* mean |

No metric is hardcoded. Summary cells are Excel formulas over Raw Data, and Raw
Data is generated by `analytics_service.per_case_table()` — the same function
the app's Analytics page renders. The workbook was recalculated with LibreOffice
to confirm every formula resolves to the expected value.

## 17. Evaluation

Recomputed from `data/runs/latest_run.json` every time; nothing is hardcoded.
Report: [`data/evaluation/evaluation_report.md`](data/evaluation/evaluation_report.md).

### Terminology

| Term | What it actually measures |
| --- | --- |
| **AI First-Pass Agreement** | The AI's root cause matched the case's known-correct `expected_fault`, judged by an automated concept-key grader. Agreement with the **answer key** — not with a human, not clinical accuracy. |
| **Human Review Outcome** | Accepted / Edited / Rejected recorded by a **named person**. |
| **Human Correction Rate** | (Edited + Rejected) / cases a human reviewed. |
| **Abstention Rate** | How often the assistant said "insufficient evidence" instead of guessing. Read it alongside the agreement rate. |

The earlier version of this project's dashboard said "AI vs Human Agreement".
That was the wrong name for a metric that compared the AI against the answer key
rather than against a person, and it has been corrected throughout. A test fails
the build if the phrase returns.

### Current results — **MOCK / TEST EVALUATION**

**No figure in this repository was produced by a live language model.** The
OpenAI and Anthropic integrations are implemented, wired and tested, but have
never been executed, because no API key was available. Everything below came
from the labelled mock engine and measures the pipeline and a rule/keyword
baseline — not AI accuracy.

### Running a live model evaluation

```bash
export ANTHROPIC_API_KEY=...              # or OPENAI_API_KEY=...
python3 scripts/run_diagnosis.py --provider anthropic
python3 scripts/run_evaluation.py
python3 scripts/build_responsible_ai_log.py
python3 scripts/build_dashboard.py
```

…or all of it in one step:

```bash
python3 scripts/rebuild_all.py --provider anthropic
```

Every artefact then relabels itself from `MOCK / TEST EVALUATION` to
`LIVE LLM EVALUATION` with the provider and model recorded.

## 18. Demo

[`DEMO_GUIDE.md`](DEMO_GUIDE.md) — a seven-act, ~10-minute run sheet built
around `PT-DHCP-001`: the broken lab, the real evidence, the rule checker, the
AI, a case where the AI is confidently wrong and a human catches it, the fix
applied by hand in Packet Tracer, verification recorded, and the analytics.

The screen recording `demo/NetSage_AI_Demo.mp4` (36 MB) is **not included in the
submission archive**, which is capped at 10 MB. It is supplied separately; the
archive carries the full source, dataset, evidence, review records, dashboard
and documentation.

## 19. Limitations

Full text: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). The three that matter
most:

- ⚠️ **No live-model results exist in this repository.** The provider
  integrations are implemented but unexercised — no API key was available.
  Every number here came from the labelled mock engine.
- ⚠️ **The review decisions were confirmed in one batch.** All 33 cases carry
  `human` decisions from the three named reviewers (11 each), and 10 of those
  are corrections. Each adopts a staged analysis rather than one written from
  scratch in the app; every entry says so in its notes.
- ⚠️ **One case in 33 is a verified capture.** Twenty-seven are reproducible in
  Packet Tracer; five are explicitly not, and say why. There are no `.pkt`
  files and none can be generated.

Also: the rule checker covers 13 fault families, so zero findings is not a clean
bill of health; the grader is keyword-based and can mis-grade a correct but
differently-worded diagnosis; the app has no authentication and trusts the name
typed into the reviewer box; and review storage is a local append-only file,
safe for one user at a time.

## Submission checklist

- [x] `data/cases.csv` — 33 cases across all 8 required fault types
- [x] Real Packet Tracer case integrated with its screenshots — `PT-DHCP-001`
- [x] Prompt library — `prompts/diagnose_prompt.md` + `case_intake_helper.md`
- [x] Deterministic rule checker — the mandatory 6 plus 7 more
- [x] Working frontend — 7 pages, Streamlit
- [x] Service layer separate from the UI — `app/services/`
- [x] Excel dashboard — 7 sheets, live formulas
- [x] Responsible AI log — 10 documented corrections
- [x] Evaluation report — mock/live clearly separated
- [x] Reproducible lab specs — one per case
- [x] Test suite — 276 tests
- [x] `README.md`, `COMPLIANCE.md`, `DEMO_GUIDE.md`, `docs/`
- [x] Human review decisions recorded — 33 `human` entries, 3 named reviewers, 10 corrections
- [ ] **Re-record the demo video** against this frontend — `demo/NetSage_AI_Demo.mp4` predates it
- [ ] Upload project + certificates
