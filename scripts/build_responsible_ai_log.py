#!/usr/bin/env python3
"""
Regenerate human_review/responsible_ai_log.md from the recorded run and
the review store.

    python3 scripts/build_responsible_ai_log.py

The log documents every case where the diagnosis was NOT accepted as-is:
what the AI said, how confident it was, what evidence it cited, what the
reviewer decided, the correction, and why. It is generated -- never hand
edited -- so it can never drift from the data it describes.

It also states plainly, per entry, whether the decision was recorded by a
named human or is still an unconfirmed automated triage proposal. That
distinction is the whole point of the responsible-AI requirement.
"""
from __future__ import annotations

import json

import _bootstrap  # noqa: F401
from app import config
from app.review import store as review_store


def main() -> int:
    run = json.loads((config.RUNS_DIR / "latest_run.json").read_text(encoding="utf-8"))
    cases = {c["case_id"]: c
             for c in json.loads(config.CASES_JSON.read_text(encoding="utf-8"))}
    results = {r["case_id"]: r for r in run.get("results", [])}
    reviews = review_store.current_reviews()

    corrected = [r for r in reviews.values()
                 if r.get("review_status") in ("Edited", "Rejected")]
    corrected.sort(key=lambda r: r.get("case_id", ""))
    human_corrected = [r for r in corrected if r.get("review_source") == "human"]
    assistant_corrected = [r for r in corrected
                           if r.get("review_source") == "assistant-review"]
    triage_corrected = [r for r in corrected if r.get("review_source") == "auto-triage"]

    is_mock = bool(run.get("is_mock"))
    provider_label = ("the offline deterministic heuristic engine (mock provider) - "
                      "**not a language model**" if is_mock else
                      f"`{run.get('provider')}:{run.get('model')}`")

    L: list[str] = []
    L.append("# Responsible AI Log - NetSage AI")
    L.append("")
    L.append("<!-- GENERATED FILE. Rebuild with: "
             "python3 scripts/build_responsible_ai_log.py -->")
    L.append("")
    L.append("Every diagnosis NetSage AI produces is a **recommendation**. Nothing is "
             "applied to a device, and no diagnosis is final until a person records a "
             "decision. This file documents every case where that oversight changed the "
             "answer.")
    L.append("")
    L.append("## Run under review")
    L.append("")
    L.append(f"- Diagnoses produced by: {provider_label}")
    L.append(f"- Run timestamp: `{run.get('timestamp','')}`")
    L.append(f"- Cases in run: {len(results)}")
    L.append(f"- Not accepted as-is: **{len(corrected)}** "
             f"({sum(1 for r in corrected if r['review_status']=='Edited')} Edited, "
             f"{sum(1 for r in corrected if r['review_status']=='Rejected')} Rejected)")
    L.append(f"- Of those, confirmed by a named human reviewer: **{len(human_corrected)}**")
    L.append(f"- Staged with a written AI-assistant analysis awaiting confirmation: "
             f"**{len(assistant_corrected)}**")
    L.append(f"- Staged by automated keyword triage only: **{len(triage_corrected)}**")
    L.append("")
    L.append("## The three review tiers, and why they are kept apart")
    L.append("")
    L.append("| Tier | What it is | Counts as human review? |")
    L.append("| --- | --- | --- |")
    L.append("| `human` | A named person decided | **Yes** |")
    L.append("| `assistant-review` | An AI assistant read the diagnosis against the "
             "answer key and the evidence and wrote up what it got right or wrong, "
             "staged for a person to confirm | No |")
    L.append("| `auto-triage` | The automated keyword grader proposed an outcome | No |")
    L.append("")
    L.append("Every entry below is labelled with its tier. No figure anywhere in this "
             "project counts a staged tier as human review - not the evaluation report, "
             "not the dashboard, not the analytics page.")
    L.append("")
    if is_mock:
        L.append("> **Provenance.** This run came from the mock provider: a deterministic "
                 "rule-and-keyword engine that reads the same evidence a model would "
                 "(symptom, topology note, `show` output, rule-checker findings) and never "
                 "sees the answer key. Its misses are real misses of that engine. They are "
                 "not language-model errors and must not be reported as such. Re-run with "
                 "`--provider openai` or `--provider anthropic` to produce a model log.")
        L.append("")
    if len(human_corrected) < 5:
        L.append(f"> **Human confirmation still outstanding.** {len(human_corrected)} of "
                 f"the {len(corrected)} corrections below carry a named reviewer. The "
                 f"assignment asks for at least 5 human-corrected cases, and there are "
                 f"{len(corrected)} corrections staged and written up ready to confirm. "
                 "Confirm them in the app (`streamlit run app/frontend/streamlit_app.py` "
                 "-> Human Review -> Review queue) or with "
                 "`python3 scripts/seed_reviews.py --confirm-as \"<your name>\"`.")
        L.append("")

    L.append("## Why these cases matter")
    L.append("")
    L.append("They are kept deliberately. Deleting the cases the assistant got wrong would "
             "make the accuracy figures look better and the project less honest -- and it "
             "would remove the evidence that human oversight is doing real work.")
    L.append("")
    L.append("---")
    L.append("")

    if not corrected:
        L.append("_No case in this run was edited or rejected._")
    for i, rev in enumerate(corrected, start=1):
        cid = rev["case_id"]
        case = cases.get(cid, {})
        res = results.get(cid, {})
        diag = res.get("diagnosis") or {}
        source = rev.get("review_source", "auto-triage")
        confirmed = source == "human"
        who = {
            "human": f"reviewer: **{rev.get('reviewer')}** (human decision)",
            "assistant-review": "_tier: `assistant-review` — an AI assistant's written "
                                "analysis, awaiting confirmation by a named person_",
            "auto-triage": "_tier: `auto-triage` — automated keyword grading, awaiting "
                           "confirmation by a named person_",
        }.get(source, f"_tier: `{source}`_")

        L.append(f"## {i}. Case {cid} - {case.get('category','?')} - "
                 f"{rev['review_status']}")
        L.append("")
        L.append(f"{who}  ")
        L.append(f"Concept: {case.get('concept_tag','')}  ")
        L.append(f"Severity: {case.get('severity','')} | "
                 f"Difficulty: {case.get('difficulty','')}")
        L.append("")
        L.append(f"**Symptom.** {case.get('symptom','')}")
        L.append("")
        L.append(f"**AI said** (confidence: `{diag.get('confidence','?')}`)  ")
        L.append(f"{diag.get('root_cause','(no diagnosis returned)')}")
        L.append("")
        L.append("**Evidence the AI cited.**  ")
        L.append(f"> {diag.get('evidence','(none)')}")
        L.append("")
        grounded = diag.get("evidence_grounded")
        L.append(f"**Evidence grounding check.** "
                 f"{'passed' if grounded else 'FAILED - the citation did not overlap the supplied capture' if grounded is False else 'not assessable'}"
                 f" - {diag.get('evidence_note','')}")
        L.append("")
        L.append("**Why it was not accepted.**  ")
        L.append(rev.get("correction_reason") or "(no reason recorded)")
        if source == "assistant-review":
            L.append("")
            L.append("> The analysis above was written by an AI assistant reading the "
                     "diagnosis against the case's known-correct answer and the supplied "
                     "evidence. It is staged for a person to confirm, and is not counted "
                     "as human review anywhere.")
        L.append("")
        L.append("**Correct diagnosis.**  ")
        L.append(rev.get("corrected_root_cause") or case.get("expected_fault", ""))
        L.append("")
        L.append("**Recommended fix (a recommendation only - nothing was applied).**  ")
        L.append(case.get("expected_fix", ""))
        L.append("")
        L.append(f"**Verification.** `{case.get('verification_command','')}` -> "
                 f"{case.get('expected_verification','')}")
        L.append("")
        L.append(f"**Verification status.** {rev.get('verification_status','Not verified')}")
        L.append("")
        L.append("---")
        L.append("")

    L.append("## What this tells us about where the assistant is weak")
    L.append("")
    by_cat: dict[str, int] = {}
    for rev in corrected:
        cat = cases.get(rev["case_id"], {}).get("category", "?")
        by_cat[cat] = by_cat.get(cat, 0) + 1
    if by_cat:
        L.append("Corrections by fault category:")
        L.append("")
        for cat, n in sorted(by_cat.items(), key=lambda kv: -kv[1]):
            L.append(f"- **{cat}**: {n}")
        L.append("")
    ungrounded = [r["case_id"] for r in corrected
                  if (results.get(r["case_id"], {}).get("diagnosis") or {})
                  .get("evidence_grounded") is False]
    if ungrounded:
        L.append(f"In {len(ungrounded)} of these cases ({', '.join(ungrounded)}) the "
                 "diagnosis also failed the evidence-grounding check - the cited evidence "
                 "did not overlap the supplied capture. That signal is available *before* a "
                 "human reads the answer, and it is the cheapest available warning that a "
                 "diagnosis should not be trusted.")
        L.append("")
    L.append("## Operating rule")
    L.append("")
    L.append("NetSage AI is an assistant, not an autonomous administrator. It never "
             "executes configuration. It proposes a root cause, cites the evidence it used, "
             "names the next command, and lists fix steps - and a named person accepts, "
             "edits or rejects that before anything is treated as resolved.")
    L.append("")

    config.RESPONSIBLE_AI_LOG.write_text("\n".join(L), encoding="utf-8")
    print(f"Wrote {config.RESPONSIBLE_AI_LOG}")
    print(f"  documented corrections: {len(corrected)} "
          f"({len(human_corrected)} human-confirmed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
