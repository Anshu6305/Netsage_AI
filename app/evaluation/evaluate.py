"""
NetSage AI - evaluation pipeline.

Computes every metric the project brief asks for, from the artefacts the
system actually produced -- a recorded diagnosis run plus the review store.
Nothing here is hardcoded, and nothing is adjusted to look better.

TERMINOLOGY (used consistently here, in the dashboard and in the README)
-----------------------------------------------------------------------
AI first-pass agreement
    How often the AI's root cause matched the case's known-correct
    `expected_fault`, as judged by the automated concept-key grader in
    `app/evaluation/grader.py`. It is agreement with the answer key, NOT
    agreement with a human, and NOT a measure of clinical accuracy.
Human review outcome
    What a person decided: Accepted / Edited / Rejected. Only entries
    whose `review_source` is `human` count. Staged entries -
    `assistant-review` (an AI assistant's written analysis) and
    `auto-triage` (keyword grading) - are reported separately and never
    mixed in.
Human correction rate
    (Edited + Rejected) / reviewed cases. How often oversight changed the
    answer -- the number that justifies the human-in-the-loop design.

PROVENANCE
----------
If the run was produced by the mock provider, every report this module
writes is headed "MOCK / TEST EVALUATION" and the figures are described
as an offline heuristic baseline, never as language-model accuracy.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from app import config
from app.evaluation.grader import grade
from app.review import store as review_store


def load_run(path: Path | None = None) -> dict[str, Any]:
    path = path or (config.RUNS_DIR / "latest_run.json")
    if not path.exists():
        raise FileNotFoundError(
            f"No diagnosis run found at {path}. Run `python3 scripts/run_diagnosis.py` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate(run: dict[str, Any], cases: list[dict[str, Any]] | None = None,
             reviews: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Compute the full metric set for one recorded run."""
    if cases is None:
        cases = json.loads(config.CASES_JSON.read_text(encoding="utf-8"))
    case_index = {c["case_id"]: c for c in cases}
    if reviews is None:
        reviews = review_store.current_reviews()

    results = run.get("results", [])
    provider = run.get("provider", "unknown")
    model = run.get("model", "unknown")
    is_mock = bool(run.get("is_mock", False))

    per_case: list[dict[str, Any]] = []
    verdicts: Counter[str] = Counter()
    by_category: dict[str, Counter[str]] = defaultdict(Counter)
    by_severity: dict[str, Counter[str]] = defaultdict(Counter)
    confidence_dist: Counter[str] = Counter()
    confidence_vs_verdict: dict[str, Counter[str]] = defaultdict(Counter)
    grounding = Counter()
    failures = 0

    for res in results:
        cid = res.get("case_id")
        case = case_index.get(cid, {})
        diag = res.get("diagnosis") or {}
        if not res.get("ok"):
            failures += 1
            verdicts["PIPELINE_ERROR"] += 1
            per_case.append({
                "case_id": cid, "category": case.get("category", "?"),
                "severity": case.get("severity", "?"), "verdict": "PIPELINE_ERROR",
                "proposed_status": "Rejected", "confidence": "",
                "reason": res.get("error", "unknown error"),
                "ai_root_cause": "", "expected_fault": case.get("expected_fault", ""),
                "evidence_grounded": None,
                "review_status": (reviews.get(cid) or {}).get("review_status", ""),
                "review_source": (reviews.get(cid) or {}).get("review_source", ""),
            })
            continue

        g = grade(diag.get("root_cause", ""), case.get("expected_fault", ""))
        verdicts[g["verdict"]] += 1
        by_category[case.get("category", "?")][g["verdict"]] += 1
        by_severity[case.get("severity", "?")][g["verdict"]] += 1
        conf = diag.get("confidence", "")
        confidence_dist[conf] += 1
        confidence_vs_verdict[conf][g["verdict"]] += 1
        grounded = diag.get("evidence_grounded")
        grounding["grounded" if grounded else
                  "not_grounded" if grounded is False else "unassessed"] += 1

        review = reviews.get(cid) or {}
        per_case.append({
            "case_id": cid,
            "category": case.get("category", "?"),
            "severity": case.get("severity", "?"),
            "difficulty": case.get("difficulty", ""),
            "verdict": g["verdict"],
            "proposed_status": g["proposed_status"],
            "confidence": conf,
            "reason": g["reason"],
            "ai_root_cause": diag.get("root_cause", ""),
            "expected_fault": case.get("expected_fault", ""),
            "evidence_grounded": grounded,
            "review_status": review.get("review_status", ""),
            "review_source": review.get("review_source", ""),
            "reviewer": review.get("reviewer", ""),
        })

    total = len(results)
    correct = verdicts["CORRECT"]
    partial = verdicts["PARTIAL"]
    incorrect = verdicts["INCORRECT"]
    abstained = verdicts["ABSTAINED"]
    ungradeable = verdicts["UNGRADEABLE"]
    gradeable = total - ungradeable

    # ---- human review outcomes (human-sourced only)
    human = {cid: r for cid, r in reviews.items() if r.get("review_source") == "human"}
    staged = {cid: r for cid, r in reviews.items() if r.get("review_source") != "human"}
    human_counts = Counter(r.get("review_status") for r in human.values())
    auto_counts = Counter(r.get("review_status") for r in staged.values())
    staged_tiers = Counter(r.get("review_source", "auto-triage") for r in staged.values())
    fix_states = Counter(r.get("fix_state", "RECOMMENDED") for r in reviews.values())
    n_human = len(human)
    corrections = human_counts["Edited"] + human_counts["Rejected"]

    # ---- provenance of the CASES (not of the results)
    case_provenance = Counter(c.get("provenance", "unknown") for c in cases)

    return {
        "provenance": {
            "provider": provider,
            "model": model,
            "is_mock": is_mock,
            "label": ("MOCK / TEST EVALUATION - offline deterministic heuristic engine, "
                      "not a language model" if is_mock else
                      f"MODEL-GENERATED RESULTS - {provider}:{model}"),
            "run_timestamp": run.get("timestamp", ""),
            "grading_method": "automated concept-key grader "
                              "(app/evaluation/grader.py); approximate, see "
                              "docs/LIMITATIONS.md",
        },
        "totals": {
            "total_cases": total,
            "gradeable_cases": gradeable,
            "correct_first_pass": correct,
            "partially_correct": partial,
            "incorrect": incorrect,
            "abstained_insufficient_evidence": abstained,
            "ungradeable": ungradeable,
            "pipeline_errors": failures,
        },
        "rates": {
            "first_pass_agreement": round(correct / gradeable, 4) if gradeable else 0.0,
            "first_pass_agreement_incl_partial": round((correct + partial) / gradeable, 4)
                                                 if gradeable else 0.0,
            "incorrect_rate": round(incorrect / gradeable, 4) if gradeable else 0.0,
            "abstention_rate": round(abstained / gradeable, 4) if gradeable else 0.0,
        },
        "human_review": {
            "reviewed_by_human": n_human,
            "awaiting_human_review": max(total - n_human, 0),
            "accepted": human_counts["Accepted"],
            "edited": human_counts["Edited"],
            "rejected": human_counts["Rejected"],
            "human_correction_rate": round(corrections / n_human, 4) if n_human else None,
            "auto_triage_only": {
                "count": len(staged),
                "accepted": auto_counts["Accepted"],
                "edited": auto_counts["Edited"],
                "rejected": auto_counts["Rejected"],
                "by_tier": dict(staged_tiers),
                "note": "Staged proposals - an AI assistant's written analysis "
                        "(assistant-review) or keyword grading (auto-triage). NOT human "
                        "decisions and not counted in the human correction rate.",
            },
        },
        "fix_lifecycle": {
            "counts": dict(fix_states),
            "note": "NetSage only ever sets RECOMMENDED. EXECUTED and VERIFIED are "
                    "recorded by a person describing what they did on a device.",
        },
        "case_provenance": dict(case_provenance),
        "by_category": {k: dict(v) for k, v in sorted(by_category.items())},
        "by_severity": {k: dict(v) for k, v in sorted(by_severity.items())},
        "confidence_distribution": dict(confidence_dist),
        "confidence_vs_verdict": {k: dict(v) for k, v in confidence_vs_verdict.items()},
        "evidence_grounding": dict(grounding),
        "per_case": per_case,
    }


def to_markdown(ev: dict[str, Any]) -> str:
    p, t, r, h = ev["provenance"], ev["totals"], ev["rates"], ev["human_review"]
    banner = ("> **MOCK / TEST EVALUATION.** These figures come from the offline "
              "deterministic heuristic engine (`app/ai/mock_engine.py`), not from a "
              "language model. They measure the pipeline and the rule/keyword baseline, "
              "and must not be quoted as AI accuracy."
              if p["is_mock"] else
              f"> **MODEL-GENERATED RESULTS.** Produced by `{p['provider']}:{p['model']}`.")

    lines = [
        "# NetSage AI - Evaluation Report", "",
        banner, "",
        f"- Run timestamp: `{p['run_timestamp']}`",
        f"- Provider / model: `{p['provider']}` / `{p['model']}`",
        f"- Grading method: {p['grading_method']}", "",
        "## AI first-pass performance", "",
        "*Agreement with the case's known-correct `expected_fault`, judged by the "
        "automated grader. This is agreement with the answer key, not with a human.*", "",
        "| Metric | Value |", "| --- | --- |",
        f"| Total cases | {t['total_cases']} |",
        f"| Gradeable cases | {t['gradeable_cases']} |",
        f"| Correct on first pass | {t['correct_first_pass']} |",
        f"| Partially correct | {t['partially_correct']} |",
        f"| Incorrect | {t['incorrect']} |",
        f"| Abstained (declared insufficient evidence) | "
        f"{t['abstained_insufficient_evidence']} |",
        f"| Ungradeable by the automated grader | {t['ungradeable']} |",
        f"| Pipeline errors | {t['pipeline_errors']} |",
        f"| **AI first-pass agreement** | **{r['first_pass_agreement']:.0%}** |",
        f"| First-pass agreement incl. partial | {r['first_pass_agreement_incl_partial']:.0%} |",
        f"| Abstention rate | {r['abstention_rate']:.0%} |", "",
        "## Human review outcome", "",
    ]
    if h["reviewed_by_human"] == 0:
        tiers = h["auto_triage_only"].get("by_tier", {})
        tier_text = ", ".join(f"{v} `{k}`" for k, v in sorted(tiers.items()))
        lines += [
            "**No case has been reviewed by a named human yet.**",
            "",
            f"{h['auto_triage_only']['count']} cases carry STAGED proposals "
            f"({h['auto_triage_only']['accepted']} Accepted / "
            f"{h['auto_triage_only']['edited']} Edited / "
            f"{h['auto_triage_only']['rejected']} Rejected), by tier: {tier_text}.",
            "",
            "Neither staged tier is a human decision, and neither is counted in any "
            "human figure. Confirm them in the app (Human Review -> Review queue) or "
            "with `scripts/seed_reviews.py --confirm-as \"<name>\"`.", "",
        ]
    else:
        rate = h["human_correction_rate"]
        lines += [
            "| Metric | Value |", "| --- | --- |",
            f"| Cases reviewed by a named human | {h['reviewed_by_human']} |",
            f"| Awaiting human review | {h['awaiting_human_review']} |",
            f"| Accepted | {h['accepted']} |",
            f"| Edited | {h['edited']} |",
            f"| Rejected | {h['rejected']} |",
            f"| **Human correction rate** | **{rate:.0%}** |"
            if rate is not None else "| Human correction rate | n/a |",
            "",
        ]
        if h["auto_triage_only"]["count"]:
            lines += [f"A further {h['auto_triage_only']['count']} cases hold automated "
                      "triage proposals that no human has confirmed. They are excluded "
                      "from the figures above.", ""]

    lines += ["## Agreement by issue category", "",
              "| Category | Correct | Partial | Incorrect | Abstained | Ungradeable |",
              "| --- | --- | --- | --- | --- | --- |"]
    for cat, counts in ev["by_category"].items():
        lines.append(f"| {cat} | {counts.get('CORRECT',0)} | {counts.get('PARTIAL',0)} | "
                     f"{counts.get('INCORRECT',0)} | {counts.get('ABSTAINED',0)} | "
                     f"{counts.get('UNGRADEABLE',0)} |")

    lines += ["", "## Agreement by severity", "",
              "| Severity | Correct | Partial | Incorrect | Abstained | Ungradeable |",
              "| --- | --- | --- | --- | --- | --- |"]
    for sev, counts in ev["by_severity"].items():
        lines.append(f"| {sev} | {counts.get('CORRECT',0)} | {counts.get('PARTIAL',0)} | "
                     f"{counts.get('INCORRECT',0)} | {counts.get('ABSTAINED',0)} | "
                     f"{counts.get('UNGRADEABLE',0)} |")

    lines += ["", "## Confidence distribution", "",
              "| Stated confidence | Cases | Correct | Partial | Incorrect | Abstained |",
              "| --- | --- | --- | --- | --- | --- |"]
    for conf, n in sorted(ev["confidence_distribution"].items()):
        cv = ev["confidence_vs_verdict"].get(conf, {})
        lines.append(f"| {conf or '(none)'} | {n} | {cv.get('CORRECT',0)} | "
                     f"{cv.get('PARTIAL',0)} | {cv.get('INCORRECT',0)} | "
                     f"{cv.get('ABSTAINED',0)} |")

    lines += ["", "## Dataset provenance", "",
              "*What the evaluation was run against.*", "",
              "| Tier | Cases |", "| --- | --- |"]
    for tier, n in sorted(ev.get("case_provenance", {}).items()):
        lines.append(f"| `{tier}` | {n} |")
    lines += ["",
              "Only `verified_packet_tracer` cases come from a real captured session.",
              ""]

    fl = ev.get("fix_lifecycle", {})
    if fl:
        lines += ["## Fix lifecycle", "",
                  "*NetSage only ever produces RECOMMENDED.*", "",
                  "| State | Cases |", "| --- | --- |"]
        for state, n in fl["counts"].items():
            lines.append(f"| {state} | {n} |")
        lines += ["", fl["note"], ""]

    g = ev["evidence_grounding"]
    lines += ["", "## Evidence grounding", "",
              "*Does the diagnosis's `evidence` field actually quote the supplied capture? "
              "Heuristic term-overlap check, see `app/ai/schema.py`.*", "",
              f"- Grounded: {g.get('grounded', 0)}",
              f"- Not grounded: {g.get('not_grounded', 0)}",
              f"- Not assessable: {g.get('unassessed', 0)}", "",
              "## Per-case detail", "",
              "| Case | Category | Verdict | Confidence | Grounded | Human review |",
              "| --- | --- | --- | --- | --- | --- |"]
    for c in ev["per_case"]:
        hr = (f"{c['review_status']} ({c.get('reviewer','')})"
              if c.get("review_source") == "human" else
              f"_{c['review_status']} - auto-triage_" if c.get("review_status") else "-")
        lines.append(f"| {c['case_id']} | {c['category']} | {c['verdict']} | "
                     f"{c['confidence']} | "
                     f"{'yes' if c['evidence_grounded'] else 'no' if c['evidence_grounded'] is False else '-'} | "
                     f"{hr} |")
    lines.append("")
    return "\n".join(lines)
