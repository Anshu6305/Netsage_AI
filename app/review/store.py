"""
NetSage AI - human review persistence.

Every diagnosis this system produces is a *recommendation*. It only becomes
a decision when a person records an outcome here. This module is the single
place review decisions are written and read, so the app, the scripts, the
evaluation and the dashboard can never disagree about what was decided.

Storage
-------
`human_review/review_store.jsonl` is the append-only source of truth: one
JSON object per decision, newest wins for a given case. Appending rather
than rewriting means an earlier decision is never silently erased -- the
audit trail survives.
`human_review/review_log.csv` is a flat export of the current decision per
case, for the dashboard and for anyone who wants to open it in Excel.

Provenance
----------
Each entry records `review_source`, one of three honest tiers:

    human             a person recorded this decision themselves, in the app
                      or by explicitly confirming it on the command line.
                      Only these count as human review.
    assistant-review  an AI assistant read the diagnosis against the case's
                      known-correct answer and wrote a substantive analysis of
                      what it got right or wrong. Better than keyword triage,
                      and NOT human review. Staged for a person to confirm.
    auto-triage       the automated keyword grader proposed an outcome. The
                      weakest tier; a machine comparing a machine.

That distinction is deliberate and load-bearing. An automated comparison
against the answer key is useful triage, and an assistant's analysis is
useful preparation, but calling either "human review" would defeat the
entire point of the human-in-the-loop requirement.

A review also carries the fix lifecycle, which is tracked in three
separate states because conflating them is how a tool ends up claiming it
fixed something it only suggested:

    RECOMMENDED   NetSage proposed a fix. This is all NetSage ever does.
    EXECUTED      a human applied the configuration on the device.
    VERIFIED      a human ran the verification command and saw the
                  expected result.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import config

VALID_STATUS = ("Accepted", "Edited", "Rejected")
VALID_SOURCE = ("human", "assistant-review", "auto-triage")
HUMAN_SOURCES = ("human",)

# The fix lifecycle. NetSage only ever produces RECOMMENDED; the rest record
# what a person did.
VALID_FIX_STATE = (
    "RECOMMENDED",       # proposed, nothing applied
    "EXECUTED",          # a human applied it, not yet verified
    "VERIFIED",          # applied and confirmed working
    "FAILED",            # applied and did not resolve the fault
    "NOT_APPLIED",       # deliberately not applied
)

FIELDNAMES = [
    "case_id", "review_status", "reviewer", "review_source", "review_date",
    "ai_confidence", "ai_root_cause", "ai_osi_layer",
    "corrected_root_cause", "corrected_osi_layer", "correction_reason",
    "reviewer_notes", "ai_provider", "ai_model", "ai_is_mock",
    "evidence_grounded", "fix_state", "verification_command",
    "verification_status", "final_resolution", "final_diagnosis",
]


class ReviewError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def record_review(case_id: str, review_status: str, reviewer: str,
                  review_source: str = "human",
                  ai_confidence: str = "", ai_root_cause: str = "",
                  ai_osi_layer: str = "",
                  corrected_root_cause: str = "", corrected_osi_layer: str = "",
                  correction_reason: str = "",
                  reviewer_notes: str = "", ai_provider: str = "", ai_model: str = "",
                  ai_is_mock: bool = False, evidence_grounded: Any = "",
                  fix_state: str = "RECOMMENDED",
                  verification_command: str = "", verification_status: str = "Not verified",
                  final_resolution: str = "",
                  store: Path | None = None) -> dict[str, Any]:
    """Append one review decision. Returns the stored entry."""
    if review_status not in VALID_STATUS:
        raise ReviewError(f"review_status must be one of {VALID_STATUS}, got {review_status!r}")
    if review_source not in VALID_SOURCE:
        raise ReviewError(f"review_source must be one of {VALID_SOURCE}, got {review_source!r}")
    if not str(case_id).strip():
        raise ReviewError("case_id is required.")
    reviewer = str(reviewer).strip()
    if review_source == "human" and not reviewer:
        raise ReviewError(
            "A human review must name its reviewer - an anonymous decision is not "
            "an accountable one.")
    if fix_state not in VALID_FIX_STATE:
        raise ReviewError(f"fix_state must be one of {VALID_FIX_STATE}, got {fix_state!r}")
    if review_status in ("Edited", "Rejected") and not str(correction_reason).strip():
        raise ReviewError(
            f"A '{review_status}' decision must record why the AI diagnosis was wrong.")
    if review_status == "Edited" and not str(corrected_root_cause).strip():
        raise ReviewError("An 'Edited' decision must supply the corrected root cause.")

    default_reviewer = {
        "assistant-review": "(AI assistant review - awaiting human confirmation)",
        "auto-triage": "(automated triage - unconfirmed)",
    }
    # The final diagnosis of record: the human's correction where there is one,
    # otherwise the AI's own root cause. The AI's original text is never
    # overwritten - both are stored side by side.
    final_diagnosis = (corrected_root_cause.strip()
                       if review_status != "Accepted" and corrected_root_cause.strip()
                       else ai_root_cause)

    entry = {
        "case_id": str(case_id).strip(),
        "review_status": review_status,
        "reviewer": reviewer or default_reviewer.get(review_source, ""),
        "review_source": review_source,
        "review_date": _now(),
        "ai_confidence": ai_confidence,
        "ai_root_cause": ai_root_cause,
        "ai_osi_layer": ai_osi_layer,
        "corrected_root_cause": corrected_root_cause,
        "corrected_osi_layer": corrected_osi_layer,
        "correction_reason": correction_reason,
        "reviewer_notes": reviewer_notes,
        "ai_provider": ai_provider,
        "ai_model": ai_model,
        "ai_is_mock": bool(ai_is_mock),
        "evidence_grounded": evidence_grounded,
        "fix_state": fix_state,
        "verification_command": verification_command,
        "verification_status": verification_status,
        "final_resolution": final_resolution,
        "final_diagnosis": final_diagnosis,
    }

    path = store or config.REVIEW_STORE_JSONL
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def load_all(store: Path | None = None) -> list[dict[str, Any]]:
    """Every decision ever recorded, in write order."""
    path = store or config.REVIEW_STORE_JSONL
    if not path.exists():
        return []
    entries: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            # a corrupt line must not take the whole audit trail down
            entries.append({"case_id": f"(unreadable line {line_no})",
                            "review_status": "Rejected", "reviewer": "",
                            "review_source": "auto-triage",
                            "reviewer_notes": "Corrupt store line; skipped."})
    return entries


def current_reviews(store: Path | None = None) -> dict[str, dict[str, Any]]:
    """The latest decision per case."""
    latest: dict[str, dict[str, Any]] = {}
    for entry in load_all(store):
        cid = entry.get("case_id")
        if cid:
            latest[cid] = entry
    return latest


def history_for(case_id: str, store: Path | None = None) -> list[dict[str, Any]]:
    return [e for e in load_all(store) if e.get("case_id") == case_id]


def export_csv(path: Path | None = None, store: Path | None = None) -> int:
    """Write the current decision per case to review_log.csv."""
    path = path or config.REVIEW_LOG_CSV
    rows = sorted(current_reviews(store).values(), key=lambda r: r.get("case_id", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in FIELDNAMES})
    return len(rows)


def status_counts(store: Path | None = None) -> dict[str, int]:
    counts = {s: 0 for s in VALID_STATUS}
    for entry in current_reviews(store).values():
        st = entry.get("review_status")
        if st in counts:
            counts[st] += 1
    return counts


def source_counts(store: Path | None = None) -> dict[str, int]:
    counts = {s: 0 for s in VALID_SOURCE}
    for entry in current_reviews(store).values():
        src = entry.get("review_source", "auto-triage")
        counts[src] = counts.get(src, 0) + 1
    return counts


def human_reviews(store: Path | None = None) -> dict[str, dict[str, Any]]:
    """Only decisions a named person actually made."""
    return {cid: r for cid, r in current_reviews(store).items()
            if r.get("review_source") in HUMAN_SOURCES}


def awaiting_human(store: Path | None = None) -> dict[str, dict[str, Any]]:
    """Entries staged by the assistant or the grader that no person has confirmed."""
    return {cid: r for cid, r in current_reviews(store).items()
            if r.get("review_source") not in HUMAN_SOURCES}


def fix_state_counts(store: Path | None = None) -> dict[str, int]:
    counts = {s: 0 for s in VALID_FIX_STATE}
    for entry in current_reviews(store).values():
        state = entry.get("fix_state") or "RECOMMENDED"
        counts[state] = counts.get(state, 0) + 1
    return counts
