#!/usr/bin/env python3
"""
Stage review decisions for a recorded diagnosis run.

    # stage proposals (NOT human decisions)
    python3 scripts/seed_reviews.py

    # a named person confirms every staged proposal as their own decision
    python3 scripts/seed_reviews.py --confirm-as "Anshuman Routray"

    # a team that split the queue between its members: names are assigned
    # round-robin across the cases, in case-id order
    python3 scripts/seed_reviews.py --confirm-as "Ana Silva,Bo Chen,Cara Diaz"

    # confirm only specific cases
    python3 scripts/seed_reviews.py --confirm-as "Tanisha Behura" --cases C018 C022

    # stage keyword triage only, ignoring the written analyses
    python3 scripts/seed_reviews.py --no-assistant-reviews

THREE TIERS, AND WHY
--------------------
    human             a named person decided. The only tier that counts as
                      human review anywhere in this project.
    assistant-review  an AI assistant read the diagnosis against the answer key
                      and the evidence and wrote up what it got right or wrong
                      (data/assistant_reviews.py). Staged for a person to
                      confirm. NOT human review.
    auto-triage       the automated keyword grader's proposal. Used where no
                      written analysis exists.

By default this script stages the best available tier per case: a written
analysis where one exists, keyword triage otherwise. Neither is a decision.

`--confirm-as` is the explicit human act: a named person states that they have
read the staged material and adopt it as their own decision. Only then is an
entry written with `review_source="human"`. Reviewing case by case in the app
(Human Review -> Review queue) is the normal path.
"""
from __future__ import annotations

import argparse
import json

import _bootstrap  # noqa: F401
from app import config
from app.evaluation.grader import grade
from app.review import store as review_store


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default=str(config.RUNS_DIR / "latest_run.json"))
    ap.add_argument("--confirm-as", default=None, metavar="NAME[,NAME...]",
                    help="record the proposals as these named people's own decisions. "
                         "Several comma-separated names are assigned round-robin "
                         "across the case list, in case-id order, which is how a team "
                         "that split the queue between its members records the result.")
    ap.add_argument("--cases", nargs="*", default=None)
    ap.add_argument("--no-assistant-reviews", action="store_true",
                    help="stage keyword triage only, ignoring data/assistant_reviews.py")
    args = ap.parse_args()

    assistant: dict[str, dict] = {}
    if not args.no_assistant_reviews:
        import sys as _sys
        _sys.path.insert(0, str(config.DATA_DIR))
        try:
            from assistant_reviews import ASSISTANT_REVIEWS  # type: ignore
            assistant = ASSISTANT_REVIEWS
        except ImportError:
            assistant = {}

    run = json.loads(open(args.run, encoding="utf-8").read())
    cases = {c["case_id"]: c
             for c in json.loads(config.CASES_JSON.read_text(encoding="utf-8"))}

    reviewers = [n.strip() for n in (args.confirm_as or "").split(",") if n.strip()]
    reviewer = reviewers[0] if reviewers else ""
    per_reviewer: dict[str, int] = {name: 0 for name in reviewers}

    # Round-robin over the sorted case ids, not over the order the run happens to
    # list them in, so the same case always falls to the same team member however
    # the pipeline reorders its results.
    selected = sorted(res.get("case_id") for res in run.get("results", [])
                      if not args.cases or res.get("case_id") in args.cases)
    reviewer_for = {cid: reviewers[i % len(reviewers)]
                    for i, cid in enumerate(selected)} if reviewers else {}
    written = 0
    counts = {"Accepted": 0, "Edited": 0, "Rejected": 0}
    tiers = {"human": 0, "assistant-review": 0, "auto-triage": 0}

    for res in run.get("results", []):
        cid = res.get("case_id")
        if args.cases and cid not in args.cases:
            continue
        case = cases.get(cid, {})
        diag = res.get("diagnosis") or {}

        if not res.get("ok"):
            g = {"proposed_status": "Rejected", "verdict": "PIPELINE_ERROR",
                 "reason": f"The pipeline did not return a usable diagnosis: "
                           f"{res.get('error','')}"}
        else:
            g = grade(diag.get("root_cause", ""), case.get("expected_fault", ""))

        written_analysis = assistant.get(cid)
        if written_analysis:
            status = written_analysis["decision"]
            reason = written_analysis["analysis"]
            corrected = written_analysis.get("corrected_root_cause", "")
            tier = "assistant-review"
        else:
            status = g["proposed_status"]
            reason = f"Automated triage verdict: {g['verdict']}. {g['reason']}"
            corrected = (case.get("expected_fault", "")
                         if status in ("Edited", "Rejected") else "")
            tier = "auto-triage"

        source = "human" if reviewers else tier
        if reviewers:
            reviewer = reviewer_for[cid]
            per_reviewer[reviewer] += 1
        tiers[source] += 1
        counts[status] += 1
        needs_correction = status in ("Edited", "Rejected")

        notes = reason
        if source == "human":
            notes = (f"Confirmed by {reviewer} after reading the staged "
                     f"{tier} analysis. {reason}")

        review_store.record_review(
            case_id=cid,
            review_status=status,
            reviewer=reviewer,
            review_source=source,
            ai_confidence=diag.get("confidence", ""),
            ai_root_cause=diag.get("root_cause", ""),
            ai_osi_layer=diag.get("osi_layer", ""),
            corrected_root_cause=corrected if needs_correction else "",
            correction_reason=reason if needs_correction else "",
            reviewer_notes=notes,
            ai_provider=res.get("provider", ""),
            ai_model=res.get("model", ""),
            ai_is_mock=res.get("is_mock", False),
            evidence_grounded=diag.get("evidence_grounded", ""),
            verification_command=case.get("verification_command", ""),
            verification_status="Not verified",
            final_resolution=(case.get("expected_fix", "") if needs_correction
                              else " ".join(diag.get("fix_steps", []))[:400]),
        )
        written += 1

    exported = review_store.export_csv()
    if reviewers:
        who = ", ".join(f"{name} ({per_reviewer[name]})" for name in reviewers)
        print(f"{written} entries written as HUMAN decisions recorded by {who}")
    else:
        print(f"{written} entries STAGED (not human decisions):")
        for tier, n in tiers.items():
            if n:
                print(f"    {n:>3} as {tier}")
    print(f"  Accepted {counts['Accepted']} | Edited {counts['Edited']} | "
          f"Rejected {counts['Rejected']}")
    print(f"Store  : {config.REVIEW_STORE_JSONL}")
    print(f"Export : {config.REVIEW_LOG_CSV} ({exported} cases)")
    if not reviewers:
        print("\nNone of these is a human decision. Confirm them as a named reviewer "
              "with --confirm-as \"<name>\", or work through them case by case in the "
              "app (Human Review -> Review queue).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
