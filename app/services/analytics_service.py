"""Every number the Analytics page and the Excel dashboard display.

One module computes them so the app, the spreadsheet, the evaluation report
and the responsible-AI log can never disagree. If a figure appears in two
places, it came from the same function call.

Terminology is fixed here and used unchanged everywhere downstream:

    AI first-pass agreement   the AI's root cause matched the case's
                              known-correct `expected_fault`, judged by the
                              automated grader. Agreement with the ANSWER KEY.
    Human review outcome      Accepted / Edited / Rejected recorded by a named
                              person. Staged assistant/triage entries excluded.
    Human correction rate     (Edited + Rejected) / cases a human reviewed.
"""
from __future__ import annotations

import json
from collections import Counter
from typing import Any

from app import config
from app.evaluation.evaluate import evaluate, load_run
from app.review import store
from app.rules.checks import ALL_CHECK_NAMES, MANDATORY_CHECK_NAMES
from app.services import case_service


def _safe_rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def dataset_metrics() -> dict[str, Any]:
    return case_service.dataset_summary()


def review_metrics() -> dict[str, Any]:
    current = store.current_reviews()
    human = store.human_reviews()
    staged = store.awaiting_human()

    human_status = Counter(r.get("review_status") for r in human.values())
    staged_status = Counter(r.get("review_status") for r in staged.values())
    corrections = human_status["Edited"] + human_status["Rejected"]

    return {
        "decisions_recorded": len(current),
        "reviewed_by_human": len(human),
        "awaiting_human": len(staged),
        "human": {
            "accepted": human_status["Accepted"],
            "edited": human_status["Edited"],
            "rejected": human_status["Rejected"],
            "correction_rate": _safe_rate(corrections, len(human)),
        },
        "staged": {
            "accepted": staged_status["Accepted"],
            "edited": staged_status["Edited"],
            "rejected": staged_status["Rejected"],
            "by_source": dict(Counter(r.get("review_source") for r in staged.values())),
            "note": "Staged proposals. NOT human decisions and excluded from every "
                    "human figure above.",
        },
        "fix_state": store.fix_state_counts(),
    }


def rule_checker_metrics() -> dict[str, Any]:
    """Findings from the last recorded rule-checker run."""
    if not config.RULE_FINDINGS_JSON.exists():
        return {"available": False}
    findings = json.loads(config.RULE_FINDINGS_JSON.read_text(encoding="utf-8"))
    fails = [f for f in findings if f["status"] == "FAIL"]
    return {
        "available": True,
        "total_findings": len(findings),
        "failures": len(fails),
        "passes": sum(1 for f in findings if f["status"] == "PASS"),
        "skipped": sum(1 for f in findings if f["status"] == "SKIPPED"),
        "by_check": dict(Counter(f["check"] for f in fails)),
        "by_severity": dict(Counter(f["severity"] for f in fails)),
        "cases_with_findings": len({f["related_case_id"] for f in fails}),
        "mandatory_checks": MANDATORY_CHECK_NAMES,
        "all_checks": ALL_CHECK_NAMES,
        "control_false_positives": sum(
            1 for f in fails if str(f.get("related_case_id", "")).startswith("CTRL")),
    }


def evaluation_metrics() -> dict[str, Any]:
    """The last evaluation run, or a clear 'not run yet'."""
    try:
        run = load_run()
    except FileNotFoundError:
        return {"available": False,
                "message": "No diagnosis run recorded. Run "
                           "`python3 scripts/run_diagnosis.py` first."}
    ev = evaluate(run)
    ev["available"] = True
    return ev


def provenance_metrics() -> dict[str, Any]:
    """How much of the dataset is real, reproducible, or neither."""
    summary = case_service.dataset_summary()
    by_prov = summary["by_provenance"]
    total = summary["total"]
    return {
        "counts": by_prov,
        "total": total,
        "verified_share": _safe_rate(by_prov.get("verified_packet_tracer", 0), total),
        "reproducible_share": _safe_rate(
            by_prov.get("verified_packet_tracer", 0)
            + by_prov.get("reproducible_lab_scenario", 0), total),
        "labels": {k: case_service.PROVENANCE_LABEL.get(k, k) for k in by_prov},
    }


def confidence_metrics() -> dict[str, Any]:
    ev = evaluation_metrics()
    if not ev.get("available"):
        return {"available": False}
    return {
        "available": True,
        "distribution": ev.get("confidence_distribution", {}),
        "vs_verdict": ev.get("confidence_vs_verdict", {}),
        "grounding": ev.get("evidence_grounding", {}),
    }


def overview() -> dict[str, Any]:
    """The single call the Analytics page makes."""
    ev = evaluation_metrics()
    return {
        "dataset": dataset_metrics(),
        "provenance": provenance_metrics(),
        "review": review_metrics(),
        "rules": rule_checker_metrics(),
        "evaluation": ev,
        "confidence": confidence_metrics(),
        "provenance_of_results": (ev.get("provenance") if ev.get("available")
                                  else {"label": "No run recorded", "is_mock": None}),
    }


def per_case_table() -> list[dict[str, Any]]:
    """One row per case, joining dataset + rules + AI + review.

    This is the table the Excel workbook's Raw Data sheet is built from, so
    the spreadsheet and the app are literally the same numbers.
    """
    cases = case_service.all_cases()
    reviews = store.current_reviews()
    ev = evaluation_metrics()
    per_case = {c["case_id"]: c for c in ev.get("per_case", [])} if ev.get("available") else {}

    findings: list[dict[str, Any]] = []
    if config.RULE_FINDINGS_JSON.exists():
        findings = json.loads(config.RULE_FINDINGS_JSON.read_text(encoding="utf-8"))
    fail_counts = Counter(f["related_case_id"] for f in findings if f["status"] == "FAIL")
    top_sev: dict[str, str] = {}
    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}
    for f in findings:
        if f["status"] != "FAIL":
            continue
        cid = f["related_case_id"]
        if order.get(f["severity"], 0) > order.get(top_sev.get(cid, "INFO"), 0):
            top_sev[cid] = f["severity"]

    rows = []
    for c in cases:
        cid = c["case_id"]
        e = per_case.get(cid, {})
        r = reviews.get(cid, {})
        rows.append({
            "case_id": cid,
            "category": c["category"],
            "severity": c["severity"],
            "difficulty": c.get("difficulty", ""),
            "osi_layer": c["osi_layer"],
            "concept_tag": c["concept_tag"],
            "provenance": c.get("provenance", ""),
            "ai_verdict": e.get("verdict", ""),
            "ai_confidence": e.get("confidence", ""),
            "ai_correct_first_pass": "Yes" if e.get("verdict") == "CORRECT" else "No",
            "evidence_grounded": e.get("evidence_grounded", ""),
            "ai_root_cause": e.get("ai_root_cause", ""),
            "review_status": r.get("review_status", ""),
            "review_source": r.get("review_source", ""),
            "reviewer": r.get("reviewer", ""),
            "human_reviewed": "Yes" if r.get("review_source") in store.HUMAN_SOURCES else "No",
            "fix_state": r.get("fix_state", ""),
            "verification_status": r.get("verification_status", ""),
            "final_diagnosis": r.get("final_diagnosis", ""),
            "rule_findings_fail": int(fail_counts.get(cid, 0)),
            "top_rule_severity": top_sev.get(cid, ""),
        })
    return rows
