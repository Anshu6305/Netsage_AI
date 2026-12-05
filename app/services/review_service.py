"""Human review and the fix/verify lifecycle."""
from __future__ import annotations

from typing import Any

from app.evaluation.grader import grade
from app.review import store

VALID_STATUS = store.VALID_STATUS
VALID_FIX_STATE = store.VALID_FIX_STATE

SOURCE_LABEL = {
    "human": "Human review",
    "assistant-review": "AI assistant review — awaiting human confirmation",
    "auto-triage": "Automated triage — not a review",
}

FIX_STATE_LABEL = {
    "RECOMMENDED": "Recommended (nothing applied)",
    "EXECUTED": "Executed by a human (not yet verified)",
    "VERIFIED": "Verified working",
    "FAILED": "Applied but did not resolve the fault",
    "NOT_APPLIED": "Deliberately not applied",
}


# An alias, not a subclass: the store raises `store.ReviewError`, and callers
# that catch `review_service.ReviewError` must catch those too. Subclassing
# would have caught nothing.
ReviewError = store.ReviewError


def record(case: dict[str, Any], diagnosis: Any, decision: str, reviewer: str,
           corrected_root_cause: str = "", corrected_osi_layer: str = "",
           correction_reason: str = "", notes: str = "",
           review_source: str = "human") -> dict[str, Any]:
    """Record a decision on a diagnosis.

    The AI's original diagnosis is never overwritten. The entry keeps the AI
    root cause and OSI layer alongside the human's correction, and derives a
    `final_diagnosis` from whichever should stand.
    """
    d = diagnosis
    return store.record_review(
        case_id=case.get("case_id", ""),
        review_status=decision,
        reviewer=reviewer,
        review_source=review_source,
        ai_confidence=getattr(d, "confidence", "") or "",
        ai_root_cause=getattr(d, "root_cause", "") or "",
        ai_osi_layer=getattr(d, "osi_layer", "") or "",
        corrected_root_cause=corrected_root_cause,
        corrected_osi_layer=corrected_osi_layer,
        correction_reason=correction_reason,
        reviewer_notes=notes,
        ai_provider=getattr(d, "provider", "") or "",
        ai_model=getattr(d, "model", "") or "",
        ai_is_mock=bool(getattr(d, "is_mock", False)),
        evidence_grounded=getattr(d, "evidence_grounded", ""),
        fix_state="RECOMMENDED",
        verification_command=case.get("verification_command", ""),
        verification_status="Not verified",
    )


def record_verification(case_id: str, fix_state: str, observed: str,
                        reviewer: str, verification_command: str = "") -> dict[str, Any]:
    """Update the fix lifecycle for a case that already has a decision.

    Requires an existing review: verification follows review, never replaces
    it. Everything from the original decision is carried forward so the audit
    trail stays complete.
    """
    current = store.current_reviews().get(case_id)
    if current is None:
        raise ReviewError(
            f"{case_id} has no review decision yet. A fix cannot be verified before "
            f"the diagnosis it came from has been accepted, edited or rejected.")
    if fix_state not in VALID_FIX_STATE:
        raise ReviewError(f"fix_state must be one of {VALID_FIX_STATE}")
    if fix_state in ("EXECUTED", "VERIFIED", "FAILED") and not observed.strip():
        raise ReviewError(
            f"Recording a fix as {fix_state} requires a note describing what was "
            f"actually done and what was observed.")
    if fix_state in ("EXECUTED", "VERIFIED", "FAILED") and not reviewer.strip():
        raise ReviewError("Recording what was done on a device requires a named person.")

    status_text = {
        "RECOMMENDED": "Not verified",
        "EXECUTED": "Fix applied - not yet verified",
        "VERIFIED": "Fix applied - verified working",
        "FAILED": "Fix applied - did not resolve",
        "NOT_APPLIED": "Fix not applied",
    }[fix_state]

    return store.record_review(
        case_id=case_id,
        review_status=current["review_status"],
        reviewer=reviewer or current.get("reviewer", ""),
        review_source=current.get("review_source", "human") if not reviewer else "human",
        ai_confidence=current.get("ai_confidence", ""),
        ai_root_cause=current.get("ai_root_cause", ""),
        ai_osi_layer=current.get("ai_osi_layer", ""),
        corrected_root_cause=current.get("corrected_root_cause", ""),
        corrected_osi_layer=current.get("corrected_osi_layer", ""),
        correction_reason=current.get("correction_reason", ""),
        reviewer_notes=current.get("reviewer_notes", ""),
        ai_provider=current.get("ai_provider", ""),
        ai_model=current.get("ai_model", ""),
        ai_is_mock=current.get("ai_is_mock", False),
        evidence_grounded=current.get("evidence_grounded", ""),
        fix_state=fix_state,
        verification_command=verification_command or current.get("verification_command", ""),
        verification_status=status_text,
        final_resolution=observed,
    )


def confirm_as_human(case_id: str, reviewer: str,
                     notes: str = "") -> dict[str, Any]:
    """A person adopts a staged assistant/triage entry as their own decision.

    This is the only way a staged entry becomes human review. It rewrites
    nothing: the staged entry stays in the append-only trail, and this adds a
    new entry attributed to the person.
    """
    current = store.current_reviews().get(case_id)
    if current is None:
        raise ReviewError(f"{case_id} has nothing staged to confirm.")
    if not reviewer.strip():
        raise ReviewError("Confirming a decision requires your name.")
    prior = SOURCE_LABEL.get(current.get("review_source", ""), "a staged entry")
    return store.record_review(
        case_id=case_id,
        review_status=current["review_status"],
        reviewer=reviewer,
        review_source="human",
        ai_confidence=current.get("ai_confidence", ""),
        ai_root_cause=current.get("ai_root_cause", ""),
        ai_osi_layer=current.get("ai_osi_layer", ""),
        corrected_root_cause=current.get("corrected_root_cause", ""),
        corrected_osi_layer=current.get("corrected_osi_layer", ""),
        correction_reason=current.get("correction_reason", ""),
        reviewer_notes=(f"Confirmed by {reviewer} after reading the staged analysis "
                        f"({prior}). {notes}").strip(),
        ai_provider=current.get("ai_provider", ""),
        ai_model=current.get("ai_model", ""),
        ai_is_mock=current.get("ai_is_mock", False),
        evidence_grounded=current.get("evidence_grounded", ""),
        fix_state=current.get("fix_state", "RECOMMENDED"),
        verification_command=current.get("verification_command", ""),
        verification_status=current.get("verification_status", "Not verified"),
        final_resolution=current.get("final_resolution", ""),
    )


def triage_hint(ai_root_cause: str, expected_fault: str) -> dict[str, Any]:
    """The automated grader's opinion, for display next to the review controls.

    Shown so a reviewer can see what the machine thinks and disagree with it.
    It is never recorded as their decision.
    """
    return grade(ai_root_cause, expected_fault)


def current_for(case_id: str) -> dict[str, Any] | None:
    return store.current_reviews().get(case_id)


def history_for(case_id: str) -> list[dict[str, Any]]:
    return store.history_for(case_id)


def all_current() -> dict[str, dict[str, Any]]:
    return store.current_reviews()


def queue(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Cases awaiting a human decision, hardest-to-ignore first.

    Ordering: cases the AI got wrong come first (they are where oversight
    matters most), then by severity.
    """
    reviews = store.current_reviews()
    sev = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Info": 0}
    rows = []
    for case in cases:
        entry = reviews.get(case["case_id"])
        if entry and entry.get("review_source") in store.HUMAN_SOURCES:
            continue
        rows.append({
            "case_id": case["case_id"],
            "category": case["category"],
            "severity": case["severity"],
            "provenance": case.get("provenance", ""),
            "staged_status": (entry or {}).get("review_status", ""),
            "staged_source": (entry or {}).get("review_source", ""),
            "staged_reason": (entry or {}).get("correction_reason", ""),
            "staged_notes": (entry or {}).get("reviewer_notes", ""),
            "ai_root_cause": (entry or {}).get("ai_root_cause", ""),
            "corrected_root_cause": (entry or {}).get("corrected_root_cause", ""),
            "expected_fault": case.get("expected_fault", ""),
        })
    rows.sort(key=lambda r: (r["staged_status"] == "Accepted",
                             -sev.get(r["severity"], 0), r["case_id"]))
    return rows


def export() -> int:
    return store.export_csv()


def counts() -> dict[str, Any]:
    return {
        "status": store.status_counts(),
        "source": store.source_counts(),
        "fix_state": store.fix_state_counts(),
        "human": len(store.human_reviews()),
        "awaiting": len(store.awaiting_human()),
    }
