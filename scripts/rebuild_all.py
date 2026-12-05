#!/usr/bin/env python3
"""
Rebuild every generated artefact in dependency order.

    python3 scripts/rebuild_all.py                  # mock provider
    python3 scripts/rebuild_all.py --provider openai
    python3 scripts/rebuild_all.py --provider anthropic --confirm-as "Your Name"

Order:
    1. data/build_cases.py              dataset + evidence files + snapshots
                                        (includes the verified real-lab cases)
    2. scripts/build_lab_specs.py       reproducible lab specification per case
    3. scripts/run_rule_checker.py      deterministic findings
    4. scripts/run_diagnosis.py         AI run (provider of your choice)
    5. scripts/seed_reviews.py          staged proposals (or confirmed decisions)
    6. scripts/run_evaluation.py        metrics
    7. scripts/build_responsible_ai_log.py
    8. scripts/build_dashboard.py       spreadsheet

Stops at the first failure and returns its exit code.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(args: list[str]) -> int:
    print("\n" + "=" * 72)
    print("$ python3 " + " ".join(args))
    print("=" * 72)
    return subprocess.call([sys.executable, *args], cwd=ROOT)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--confirm-as", default=None, metavar="NAME[,NAME...]",
                    help="record the triage proposals as these named people's decisions; "
                         "several comma-separated names are split round-robin across "
                         "the cases")
    ap.add_argument("--fresh-reviews", action="store_true",
                    help="delete the review store first (loses the audit trail)")
    args = ap.parse_args()

    if args.fresh_reviews:
        store = ROOT / "human_review" / "review_store.jsonl"
        if store.exists():
            store.unlink()
            print(f"removed {store}")

    diagnosis = ["scripts/run_diagnosis.py"]
    if args.provider:
        diagnosis += ["--provider", args.provider]
    if args.model:
        diagnosis += ["--model", args.model]

    seed = ["scripts/seed_reviews.py"]
    if args.confirm_as:
        seed += ["--confirm-as", args.confirm_as]

    for step in (["data/build_cases.py"], ["scripts/build_lab_specs.py"],
                 ["scripts/run_rule_checker.py"], diagnosis, seed,
                 ["scripts/run_evaluation.py"],
                 ["scripts/build_responsible_ai_log.py"], ["scripts/build_dashboard.py"]):
        code = run(step)
        if code != 0:
            print(f"\nSTOPPED: `{' '.join(step)}` exited {code}")
            return code

    print("\n" + "=" * 72)
    print("All artefacts rebuilt. Launch the app with:")
    print("    streamlit run app/frontend/streamlit_app.py")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
