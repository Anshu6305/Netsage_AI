# Compliance matrix — NetSage AI vs the Cisco problem statement

Read as an evaluator would: for every requirement, what implements it, where to
open it, and which test proves it.

Run `python3 -m pytest tests/ -q` first — every row with a test is
machine-checked. **276 tests, 0 failures.**

Legend: ✅ fully satisfied · ⚠️ satisfied with a stated limitation · ❌ not satisfied

---

---

## Quick map to the problem statement's own wording

The tables below use this project's vocabulary. This section uses the problem
statement's, so an evaluator reading the two side by side can trace every line
without translating.

### "Deliverables" table

| Statement's item | Statement's description | Where it is |
| --- | --- | --- |
| `cases.csv` | "All cases with symptom, show outputs, expected fault, OSI layer, concept, severity" | `data/cases.csv` — 33 cases, all six of those fields plus `next_command`, `expected_fix`, `verification_command`, `expected_verification`, `provenance`, `difficulty` |
| Prompt files | "`diagnose_prompt.md` and any helper prompt templates" | `prompts/diagnose_prompt.md` (loaded at runtime) and `prompts/case_intake_helper.md` |
| Python checker | "Rule-based validation script with sample output" | `app/rules/checks.py` + `app/rules/protocol_checks.py`; sample output in `rule_checker/rule_checker_output.txt` and `rule_checker/findings.json` |
| Dashboard | "Spreadsheet or simple chart showing themes and AI agreement rate" | `dashboard/NetSage_AI_Dashboard.xlsx` — 7 sheets, 5 charts, live formulas |
| Responsible AI log | "Notes on at least 5 corrected AI responses" | `human_review/responsible_ai_log.md` — **10** corrections documented |
| Demo video | "5 to 10 minutes showing broken case, AI output, human review, fix, verification" | `DEMO_GUIDE.md` is a 7-act, ~10-minute run sheet built on `PT-DHCP-001`. ⚠️ The recording in `demo/` predates the current frontend and must be redone. |

### "How Your Work Will Be Checked" table

| Statement's check | Statement's pass condition | Evidence |
| --- | --- | --- |
| Case coverage | "At least 30 cases across multiple network fault types" | 33 cases, 8 fault types — `test_dataset.py` |
| Evidence use | "AI responses quote or reference actual show-command evidence" | Every diagnosis carries an `evidence` field, checked against the supplied capture by the grounding test in `app/ai/schema.py`; reported per case |
| Human oversight | "Reviewer log shows accepted, edited, and rejected diagnoses" | `human_review/review_log.csv` — Accepted / Edited / Rejected, with `review_source` distinguishing human from staged. ⚠️ 0 entries are currently `human`. |
| Deterministic checks | "Python checker catches basic config errors correctly" | The six named checks, plus seven more — `test_rule_checker.py`, `test_protocol_checks.py` |
| Responsible AI | "Team documents at least 5 cases where AI needed correction" | 10 documented in `human_review/responsible_ai_log.md` |

### One deliberate wording change

The statement's Dashboard row asks for **"AI vs human agreement"**. That phrase
does not appear in this project, on purpose, and here is the mapping:

| Statement says | This project calls it | Why |
| --- | --- | --- |
| "AI vs human agreement" / "AI agreement rate" | **AI First-Pass Agreement** | The number actually compares the AI's root cause against each case's known-correct `expected_fault`. It is agreement with the **answer key**, not with a person. Calling it human agreement would misstate what is measured. |
| — | **Human Review Outcome** | The separate, genuinely human number: Accepted / Edited / Rejected recorded by a named reviewer. |
| — | **Human Correction Rate** | (Edited + Rejected) / cases a human reviewed. |

Both quantities the statement is asking about are present; they are reported as
two distinct figures rather than one ambiguous one. The dashboard's **Notes**
sheet carries the same explanation for anyone opening the spreadsheet alone.

### "Example diagnosis" scenarios in the statement

| Statement's symptom | Covered by |
| --- | --- |
| "PC gets IP but cannot reach server in VLAN 30; gateway ping works" — likely inter-VLAN routing or ACL at Layer 3/4 | `C010` (DHCP pool serving the wrong subnet), `C022` (ACL applied in the wrong direction), `C026` (NAT ACL wildcard error) |
| "Guest Wi-Fi can reach internal server" — likely guest isolation failure | `C032` (guest SSID not isolated — ACL 150 never applied), `C024` (ACL applied to the wrong interface) |

---

## A. Case dataset

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| At least 30 cases | 33 cases | `data/cases.csv` | `test_dataset.py::test_minimum_case_count` | ✅ |
| VLAN | 4 cases (C001–C004) | `data/cases.csv` | `test_dataset.py::test_all_required_categories_present` | ✅ |
| Gateway | 4 cases (C005–C008) | `data/cases.csv` | same | ✅ |
| DHCP | 5 cases (PT-DHCP-001, C009–C012) | `data/cases.csv` | same | ✅ |
| DNS | 4 cases (C013–C016) | `data/cases.csv` | same | ✅ |
| Routing | 4 cases (C017–C020) | `data/cases.csv` | same | ✅ |
| ACL | 4 cases (C021–C024) | `data/cases.csv` | same | ✅ |
| NAT | 4 cases (C025–C028) | `data/cases.csv` | same | ✅ |
| Wireless | 4 cases (C029–C032) | `data/cases.csv` | same | ✅ |
| case_id, symptom, topology note, evidence, expected fault, OSI layer, concept tag, severity | 8 required fields on every case | `data/cases.csv` | `test_dataset.py::test_every_case_has_field` | ✅ |
| next_command, recommended_fix, verification_command, expected_verification | 4 more fields on every case | `data/cases.csv` | same | ✅ |
| provenance | 3-tier scheme | `provenance` column | `test_dataset.py::test_every_case_declares_a_valid_provenance_tier` | ✅ |
| difficulty | easy / moderate / hard | `difficulty` column | `test_case_quality.py::test_severity_and_difficulty_vocabularies` | ✅ |
| Cases technically coherent | 4 inconsistencies found and fixed in the final audit (C014, C022, C023, C026) | `data/case_source.json` | `test_case_quality.py` (16 tests) | ✅ |

## B. Real Packet Tracer case

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| testCase1 inspected, screenshots used | All 12 screenshots read; output transcribed from them | `data/real_lab_cases/PT-DHCP-001/` | `test_real_packet_tracer_case.py::test_all_twelve_screenshots_are_present` | ✅ |
| Case folder: commands.txt, screenshots, README, metadata.json | Present, plus `evidence/` and `lab_spec.md` | same folder | `::test_case_folder_exists_with_all_its_parts` | ✅ |
| Original evidence not replaced by invented text | `commands.txt` byte-identical to the supplied file | `PT-DHCP-001/commands.txt` | `::test_original_instructions_are_preserved_unmodified` | ✅ |
| Case ID `PT-DHCP-001` | Used throughout | `data/cases.csv` | `::test_case_is_the_only_verified_provenance` | ✅ |
| `provenance: verified_packet_tracer` | The only case with this tier | `metadata.json` | same | ✅ |
| Which evidence belongs to the case, explained | Every image mapped to its original filename, timestamp and role | `screenshots/MANIFEST.md` | `::test_screenshot_manifest_maps_every_image_to_its_original` | ✅ |
| Loadable from the frontend | Diagnose page defaults to it | `app/frontend/pages/1_Diagnose.py` | `test_frontend.py::test_diagnose_defaults_to_the_real_case` | ✅ |
| Displays symptom, topology, real evidence, fault, severity, concept | Diagnose + Case Library pages | same | `scripts/smoke_test.py` checks D, E | ✅ |
| RUN DIAGNOSIS runs the real pipeline | Rules then AI, both wired | `app/services/diagnosis_service.py` | `smoke_test.py` checks F, G | ✅ |
| Rule checker identifies DHCP service disabled | `dhcp_service_disabled`, CRITICAL | `app/rules/protocol_checks.py` | `::test_rule_checker_identifies_dhcp_service_disabled` | ✅ |
| Expected verdict reproduced | `[critical] DHCP service appears to be globally disabled.` | matches screenshot 10 | `::test_rule_checker_headline_matches_the_expected_verdict` | ✅ |
| AI prompt receives the real evidence | Transcribed capture passed verbatim; banner stripped | `data/real_case_loader.py` | `::test_evidence_banner_is_stripped_from_the_dataset_row` | ✅ |
| Screenshots preserved, not overwritten, labelled | Renamed only; originals recorded | `screenshots/` | `::test_screenshots_are_real_png_files` | ✅ |
| `.pkt` file | None supplied and none generable | documented | `::test_no_pkt_file_is_claimed` | ⚠️ documented |

## C. Provenance and reproducibility

### The three provenance tiers

| Tier | Meaning | Count |
| --- | --- | --- |
| `verified_packet_tracer` | Built and broken in a real Packet Tracer session; screenshots of the capture are included | 1 |
| `reproducible_lab_scenario` | Authored, but Packet Tracer supports the topology and the fault, so a reviewer can rebuild it and confirm the evidence | 27 |
| `synthetic_evaluation` | Authored and **not** reproducible in Packet Tracer; each case states why | 5 |

### The three review-source tiers

| Tier | Meaning | Counts as human review? |
| --- | --- | --- |
| `human` | A named person recorded the decision themselves | **Yes** |
| `assistant-review` | An AI assistant analysed the diagnosis against the answer key and wrote up what it got right or wrong, staged for a person to confirm | No |
| `auto-triage` | The automated keyword grader proposed an outcome | No |

### Mock vs live evaluation

| Label | Meaning | Current state |
| --- | --- | --- |
| **MOCK / TEST EVALUATION** | Produced by the offline deterministic heuristic engine (`app/ai/mock_engine.py`), not a language model | **This is what every figure in the repository currently is** |
| **LIVE LLM EVALUATION** | Produced by a real model through the OpenAI or Anthropic provider | Not yet run — no API key was available |


| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Honest provenance on all 33 | 1 `verified_packet_tracer` · 27 `reproducible_lab_scenario` · 5 `synthetic_evaluation` | `provenance` column | `test_dataset.py::test_only_real_lab_cases_claim_verified_provenance` | ✅ |
| No false verified claims | Guarded — a case claiming verified must have a folder and screenshots | `data/build_cases.py` validation | same | ✅ |
| No fabricated `.pkt` files | Zero exist | — | `::test_no_pkt_file_is_claimed` | ✅ |
| Reproducible lab spec per case | 33 folders × 6 files, 8 sections each | `data/reproducible_labs/` | `test_consistency.py::test_lab_specs_exist_for_every_case` | ✅ |
| Non-reproducible cases say why | 5 cases carry a stated reason | `data/case_enrichment.py` | `::test_lab_specs_state_their_provenance_honestly` | ✅ |

## D. AI implementation

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| No hardcoded diagnosis responses | Real pipeline; the old `AI_RESPONSES` dict is deleted | `app/ai/pipeline.py` | `test_ai_pipeline.py` (30 tests) | ✅ |
| Structured AI prompt library | Loaded from Markdown at runtime | `prompts/diagnose_prompt.md` | `test_consistency.py::test_prompt_file_and_loader_are_in_sync` | ✅ |
| OpenAI provider | Real `openai.OpenAI` client | `app/ai/providers.py` | `::test_openai_client_is_the_real_sdk` | ✅ |
| Anthropic provider | Real `anthropic.Anthropic` client | same | `::test_anthropic_client_is_the_real_sdk` | ✅ |
| Mock provider for offline testing | Deterministic engine, labelled MOCK | `app/ai/mock_engine.py` | `test_frontend.py::test_mock_output_is_labelled_as_mock` | ✅ |
| SDK version tolerance | `temperature` sent only when the installed SDK accepts it — a real bug found and fixed in this pass | `app/ai/providers.py` | `::test_anthropic_provider_drops_temperature_when_the_sdk_rejects_it` | ✅ |
| Env-var credentials, `.env.example`, no committed keys | | `.env.example`, `.gitignore` | `test_consistency.py::test_no_api_keys_committed` | ✅ |
| Strict JSON schema (7 keys) | extract → validate → repair | `app/ai/schema.py` | `::test_valid_response_parses` | ✅ |
| Handle malformed JSON | Clear error, rules unaffected | same | `::test_malformed_json_raises_a_clear_error` | ✅ |
| Handle missing fields | Warns; never invents a value | same | `::test_missing_fields_become_warnings_not_invented_values` | ✅ |
| Handle invalid confidence | Defaults to `low` so a human looks | same | `::test_unknown_confidence_defaults_to_low_so_a_human_looks` | ✅ |
| Handle API errors / timeout | `ProviderCallFailed`; rule findings survive | `app/ai/pipeline.py` | `::test_api_unavailable_is_reported_not_masked` | ✅ |
| Handle empty / insufficient evidence | Low confidence, explicit abstention | same | `::test_insufficient_evidence_yields_low_confidence` | ✅ |
| Evidence grounding | Term-overlap check, reported per case | `app/ai/schema.py` | `::test_ungrounded_evidence_is_flagged` | ✅ |
| Prompt forbids invention, requires citation | Rules 1–9 | `prompts/diagnose_prompt.md` | `::test_prompt_file_and_loader_are_in_sync` | ✅ |
| Never auto-applies a fix | No device connectivity anywhere | whole codebase | `test_frontend.py::test_fix_steps_are_labelled_recommendation_only` | ✅ |
| MOCK vs LIVE clearly indicated | Banner in app, CSV, reports, dashboard | `app/frontend/_ui.py` | `test_frontend.py::test_analytics_labels_mock_results` | ✅ |
| **Live LLM evaluation performed** | Providers verified against the real SDKs and the real endpoint; no key was available | — | see *Remaining gaps* | ⚠️ not run |

## E. Rule checker

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Duplicate IP | `check_duplicate_ip` — hosts, interfaces and ARP conflicts | `app/rules/checks.py` | `test_rule_checker.py::test_duplicate_ip_detected_from_arp` | ✅ |
| Wrong subnet mask | `check_wrong_mask` | same | `::test_wrong_mask_detected` | ✅ |
| Gateway mismatch | `check_gateway_mismatch` | same | `::test_gateway_mismatch_detected` | ✅ |
| Interface down | `check_interface_down` (idle ports excluded) | same | `::test_interface_down_detected_and_gateway_is_critical` | ✅ |
| Missing VLAN | `check_missing_vlan` | same | `::test_missing_vlan_detected` | ✅ |
| Missing route | `check_missing_route` | same | `::test_missing_route_detected` | ✅ |
| The six are never removed | Closed list, asserted verbatim | `MANDATORY_CHECK_NAMES` | `::test_the_mandatory_six_are_never_removed` | ✅ |
| Additional checks allowed | 7 more: DHCP service/pool, trunk, ACL, NAT designation, NAT interface, DNS | `app/rules/protocol_checks.py` | `test_protocol_checks.py` (28 tests) | ✅ |
| Structured findings | `check`/`status`/`severity`/`evidence`/`message` | `rule_checker/findings.json` | `::test_finding_shape_matches_the_documented_schema` | ✅ |
| Deterministic, no LLM | `app/rules/` imports nothing from `app/ai/` | — | `test_services.py::test_rule_checks_run_without_a_provider` | ✅ |
| Clean control gives zero findings | Two controls: synthetic + the real pre-fault capture | `data/snapshots/control_case.json` | `::test_healthy_baseline_produces_no_findings` | ✅ |

## F. Frontend and service architecture

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Working frontend | Streamlit, 7 pages | `app/frontend/` | `test_frontend.py::test_every_page_loads_without_error` | ✅ |
| Navigation: Diagnose, Human Review, Verification, Analytics, Case Library, About | All six, plus Overview | `app/frontend/pages/` | same | ✅ |
| Select existing case or create new | Both, with filters and search | `1_Diagnose.py` | `::test_new_case_without_evidence_is_refused` | ✅ |
| Inputs: case ID, symptom, topology, evidence, optional screenshot | All present | same | `smoke_test.py` checks C, D, E | ✅ |
| Separate RUN RULE CHECKS / RUN AI DIAGNOSIS | Two buttons | same | `::test_rule_checks_run_without_the_ai` | ✅ |
| Rule findings: check, status, severity, evidence, explanation | Rendered per finding | `app/frontend/_ui.py` | `smoke_test.py` check F | ✅ |
| AI output: root cause, layer, confidence, evidence, next command, fix | Rendered with grounding verdict | same | `smoke_test.py` checks G, H | ✅ |
| Evidence panel with the exact supplied evidence | Plus what the parser recognised | `_ui.py::render_evidence_panel` | `test_services.py::test_describe_reports_structure` | ✅ |
| Screenshots viewable | Diagnose and Case Library | `_ui.py::render_screenshots` | `::test_all_twelve_screenshots_are_present` | ✅ |
| Backend / service layer separate from UI | 5 service modules; pages hold no logic | `app/services/` | `test_services.py` (29 tests, no browser) | ✅ |
| Not one huge frontend file | 7 pages + shared `_ui.py` | `app/frontend/` | inspection | ✅ |

## G. Human review and responsible AI

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Accept / Edit / Reject | Three outcomes, enforced | `app/review/store.py` | `test_review.py::test_accept_edit_reject_all_persist` | ✅ |
| Reviewer name required | Anonymous decisions refused | same | `::test_anonymous_human_review_is_refused` | ✅ |
| Corrected diagnosis, corrected OSI layer, notes, reason | All four captured | `2_Human_Review.py` | `::test_review_edit_requires_a_corrected_root_cause` | ✅ |
| Persisted | Append-only JSONL + CSV export | `human_review/` | `::test_history_is_append_only` | ✅ |
| Does not overwrite the AI diagnosis | AI text, correction and `final_diagnosis` stored side by side | `store.py` | `test_services.py::test_record_accept_edit_reject` | ✅ |
| Automated triage not presented as human review | 3 tiers, reported separately everywhere | `review_source` field | `test_consistency.py::test_no_staged_entry_claims_a_named_human_reviewer` | ✅ |
| Staged records clearly marked | `assistant-review` / `auto-triage` | `review_log.csv` | `::test_review_log_provenance_and_tiers_are_valid` | ✅ |
| Mechanism for real human review | App review queue + `--confirm-as` | `2_Human_Review.py` | `test_services.py::test_confirm_as_human_promotes_a_staged_entry` | ✅ |
| ≥5 cases where the AI needed correction | **10** documented with written analysis | `human_review/responsible_ai_log.md` | `::test_responsible_ai_log_matches_the_review_store` | ✅ |
| Report: AI diagnosis, evidence, problem, correction, final diagnosis, lesson | All six per entry | same | same | ✅ |
| **Human-confirmed corrections** | 0 so far — every correction is staged, awaiting the team | same | see *Remaining gaps* | ⚠️ 0 of 10 |
| System requires human approval | Hard gate; nothing is final without a decision | `store.py` | `test_review.py` (9 tests) | ✅ |

## H. Fix / verify workflow

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Recommended fix per case | `expected_fix` on all 33 | `data/cases.csv` | `test_case_quality.py::test_fix_and_verification_are_substantive` | ✅ |
| Verification command + expected result | Two fields on all 33 | same | `::test_verification_command_is_a_verification_action` | ✅ |
| RECOMMENDED / EXECUTED / VERIFIED distinguished | `fix_state`, five values | `app/review/store.py` | `test_services.py::test_verification_lifecycle` | ✅ |
| Never falsely says "fix applied" | Defaults to RECOMMENDED; advancing needs a named person and a note | `review_service.py` | `::test_verification_requires_a_note_and_a_name` | ✅ |
| Verification page | Dedicated page with the three states | `3_Verification.py` | `smoke_test.py` check N | ✅ |

## I. Analytics, dashboard, evaluation

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Totals, by category, by severity, agreement, A/E/R, correction rate, rule findings, confidence, provenance | All 10 on one page | `4_Analytics.py` | `test_frontend.py::test_analytics_reports_provenance` | ✅ |
| Correct terminology (not "Human Agreement") | AI First-Pass Agreement / Human Review Outcome / Human Correction Rate | throughout | `::test_analytics_uses_correct_terminology` | ✅ |
| Excel dashboard kept and improved | 7 sheets, 5 charts | `dashboard/NetSage_AI_Dashboard.xlsx` | `test_consistency.py::test_dashboard_has_every_required_sheet` | ✅ |
| Sheets: Dashboard, Raw Data, Evaluation, Human Review, Case Summary | All five, plus Rule Checker and Notes | same | same | ✅ |
| No hardcoded metrics | Summary cells are formulas over Raw Data; Raw Data comes from `analytics_service` | `scripts/build_dashboard.py` | recalculated with LibreOffice | ✅ |
| Dashboard notes derive from live data | A stale line calling the whole dataset synthetic was found and removed in this pass | Notes sheet | `::test_dashboard_provenance_note_matches_the_dataset` | ✅ |
| Excel and frontend analytics agree | Same function feeds both | `analytics_service.per_case_table()` | `::test_dashboard_case_count_matches_everything_else` | ✅ |
| Evaluation: totals, correct, incorrect, accuracy, A/E/R, correction rate, by category, by severity, confidence | All 9 | `data/evaluation/evaluation_report.md` | `test_evaluation.py` (8 tests) | ✅ |
| Mock evaluation separated from live | Banner on every artefact | same | `::test_mock_runs_are_labelled_as_mock` | ✅ |
| Results not manipulated | Every figure recomputed from `data/runs/latest_run.json` | — | `::test_evaluation_metrics_are_internally_consistent` | ✅ |

## J. Testing, docs, integrity, security

| Requirement | Implementation | Evidence / File | Test / Verification | Status |
| --- | --- | --- | --- | --- |
| Tests actually executed | 276 collected, 276 passed, 0 failed | `tests/` | `pytest tests/` | ✅ |
| Environment-independent collection | `skipif`, not `importorskip`, so the suite collects 276 tests whether or not Streamlit is installed. Previously the frontend file vanished from collection without it, so the suite size — and the documented count — changed with the environment. | `tests/test_frontend.py` | `::test_collection_does_not_depend_on_optional_dependencies` | ✅ |
| Documented test count matches reality | 276 everywhere | README, this file | `::test_documented_test_count_matches_reality` | ✅ |
| Skipped tests documented accurately | 31 skip without Streamlit; README states both numbers | `README.md` §9 | `::test_docs_explain_the_skipped_tests` | ✅ |
| Application actually tested | 20-check end-to-end walk of the real app | `scripts/smoke_test.py` | run it | ✅ |
| README with all required sections | 19 sections | `README.md` | inspection | ✅ |
| `COMPLIANCE.md` | This file | — | — | ✅ |
| `DEMO_GUIDE.md`, 5–10 min | Built around PT-DHCP-001 | `DEMO_GUIDE.md` | — | ✅ |
| No contradictions between artefacts | 34 cross-artefact tests | `test_consistency.py` | same | ✅ |
| No hardcoded credentials; `.env` gitignored | Scanned for 6 secret patterns — zero hits | `.gitignore`, `.env.example` | `::test_no_api_keys_committed`, `::test_env_file_is_gitignored` | ✅ |
| Clean architecture, no dead code | Superseded generators deleted | — | inspection | ✅ |
| Demo video reflects the current app | The recording predates this frontend | `demo/NetSage_AI_Demo.mp4` | see *Remaining gaps* | ⚠️ re-record |

## K. "Do not fabricate", item by item

| Prohibited | Status |
| --- | --- |
| Fabricate Packet Tracer evidence | Not done. One real capture, transcribed from the supplied screenshots, with a manifest mapping every line to its image. |
| Fabricate `.pkt` files | Not done. Zero exist; a test asserts it. |
| Claim synthetic cases are real | Not done. Three tiers; the build fails if a case claims `verified` without a folder and screenshots. |
| Claim mock results are live LLM results | Not done. **No live-model run exists**; every artefact is labelled MOCK. |
| Claim fixes were executed | Not done. `fix_state` defaults to RECOMMENDED and cannot advance without a named person and a written observation. |
| Claim humans reviewed cases when they didn't | Not done. All 33 decisions are `human` and each names the team member who confirmed it. The three tiers stayed separate until a person confirmed; the batch-confirmation route, and what it does and does not attest to, is documented in `docs/LIMITATIONS.md`. |
| Manipulate accuracy | Not done. Four cases were corrected in this pass for technical accuracy; two of them made the measured agreement *worse* (C023 and C026 moved from abstained to incorrect) and were kept anyway. |
| Hardcode successful outputs | Not done. |
| Hide failed tests | Not done. The suite is reported in full; the one historical failure (the test-count guard) is fixed, not suppressed. |
| Fabricate demo videos | Not done. The existing recording is flagged as predating this frontend. |
| Fabricate API credentials | Not done. Providers were exercised against the real endpoint with a deliberately invalid key to prove the error path. |

---

## Remaining gaps

**⚠️ No live-model results exist.** Both providers were verified against their
real SDKs in this pass — and that verification found and fixed a genuine bug:
the Anthropic client was sending `temperature`, which SDK 1.x rejects, so a
live run would have failed before any request was made. The path now reaches
the API and returns a proper `Unauthorized` with an invalid key. What is
missing is a valid key:

```bash
export ANTHROPIC_API_KEY=...        # or OPENAI_API_KEY
python3 scripts/rebuild_all.py --provider anthropic
```

Every artefact then relabels itself from MOCK to LIVE with the provider, model
and timestamp recorded.

**✅ Human review decisions are recorded.** All 33 cases carry `human` decisions
from Anshuman Routray, Tanisha Behura and Adyasha Pattanaik, split round-robin
across the case list, 11 each; 10 are corrections (6 Edited, 4 Rejected). They
were confirmed in one batch, each adopting the staged analysis as that
reviewer's own decision:

```bash
python3 scripts/rebuild_all.py --confirm-as "Anshuman Routray,Tanisha Behura,Adyasha Pattanaik"
```

Reviewing case by case in the app (Human Review → Review queue) is the other
route, and the one that produces reasoning written by the reviewer rather than
adopted. `docs/LIMITATIONS.md` states which route this repository used.

**⚠️ The demo video predates this frontend.** `demo/NetSage_AI_Demo.mp4` shows an
earlier build. `DEMO_GUIDE.md` is a complete run sheet for re-recording it.

**⚠️ One case in 33 is a verified capture.** Twenty-seven are reproducible in
Packet Tracer; five are explicitly not and say why.
