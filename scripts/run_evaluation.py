#!/usr/bin/env python3
"""
Compute the evaluation metrics for a recorded run.

    python3 scripts/run_evaluation.py

Writes:
    data/evaluation/evaluation.json        machine-readable metrics
    data/evaluation/evaluation_report.md   human-readable report

Numbers come from the recorded run plus the review store. Nothing is
hardcoded and nothing is adjusted. Mock runs are labelled MOCK / TEST
EVALUATION throughout.
"""
from __future__ import annotations

import argparse
import json

import _bootstrap  # noqa: F401
from app import config
from app.evaluation.evaluate import evaluate, load_run, to_markdown


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default=None)
    args = ap.parse_args()

    run = load_run(config.RUNS_DIR / "latest_run.json" if not args.run
                   else __import__("pathlib").Path(args.run))
    ev = evaluate(run)

    config.EVAL_DIR.mkdir(parents=True, exist_ok=True)
    config.EVAL_JSON.write_text(json.dumps(ev, indent=2, ensure_ascii=False),
                                encoding="utf-8")
    report = to_markdown(ev)
    config.EVAL_MD.write_text(report, encoding="utf-8")

    print(report)
    print(f"\nWrote {config.EVAL_JSON}")
    print(f"Wrote {config.EVAL_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
