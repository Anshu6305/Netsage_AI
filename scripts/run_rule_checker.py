#!/usr/bin/env python3
"""
Run the deterministic rule checker over the whole case dataset plus the
healthy control case, and write the report artefacts.

    python3 scripts/run_rule_checker.py [--input path/to/cases.json]

Writes:
    rule_checker/rule_checker_output.txt   human-readable report
    rule_checker/findings.json             machine-readable findings

The control case MUST produce zero FAIL findings. If it ever does, this
script exits non-zero -- a false positive in the checker is a bug, not a
network fault.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

import _bootstrap  # noqa: F401
from app import config
from app.rules.checks import check_case, summarise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=str(config.CASES_JSON),
                    help="cases JSON file (default: data/cases.json)")
    ap.add_argument("--fails-only", action="store_true",
                    help="omit PASS/SKIPPED lines from the report")
    args = ap.parse_args()

    cases = json.loads(open(args.input, encoding="utf-8").read())
    control = json.loads(
        (config.SNAPSHOT_DIR / "control_case.json").read_text(encoding="utf-8"))

    all_findings = []
    lines = ["NetSage AI - Deterministic Rule Checker Report",
             "=" * 62,
             "Plain Python checks. No AI involved at any point.",
             "Status vocabulary: FAIL = rule violated | PASS = rule satisfied |",
             "                   SKIPPED = the evidence needed was not supplied.",
             ""]

    for case in list(cases) + [control]:
        snap, findings = check_case(
            case, expected_routes=case.get("expected_routes"),
            include_passes=not args.fails_only)
        all_findings.extend(findings)
        s = summarise(findings)
        lines.append(f"[{case['case_id']}] {case.get('category','?')} - "
                     f"{case.get('concept_tag','')}")
        lines.append(f"    evidence parsed: "
                     f"{', '.join(snap.parsed_commands) or '(no recognised commands)'}")
        lines.append(f"    FAIL={s['FAIL']}  PASS={s['PASS']}  SKIPPED={s['SKIPPED']}")
        for f in findings:
            if args.fails_only and f["status"] != "FAIL":
                continue
            lines.append(f"    -> [{f['status']:7s}][{f['severity']:8s}] "
                         f"({f['check']}) {f['message']}")
            if f["status"] == "FAIL":
                lines.append(f"           observed: {f['evidence']}")
        lines.append("")

    counts = Counter(f["status"] for f in all_findings)
    by_check = Counter(f["check"] for f in all_findings if f["status"] == "FAIL")
    control_fails = [f for f in all_findings
                     if f["related_case_id"] == control["case_id"] and f["status"] == "FAIL"]

    lines.insert(5, f"Cases evaluated: {len(cases)} + 1 healthy control")
    lines.insert(6, f"Findings: {counts['FAIL']} FAIL, {counts['PASS']} PASS, "
                    f"{counts['SKIPPED']} SKIPPED")
    lines.insert(7, "Violations by rule: " + (", ".join(f"{k}={v}" for k, v in
                                                        sorted(by_check.items())) or "none"))
    lines.insert(8, f"Control case false positives: {len(control_fails)} "
                    f"({'OK' if not control_fails else 'BUG - investigate'})")
    lines.insert(9, "")

    report = "\n".join(lines)
    print(report)
    config.RULE_REPORT_TXT.write_text(report, encoding="utf-8")
    config.RULE_FINDINGS_JSON.write_text(
        json.dumps(all_findings, indent=2), encoding="utf-8")
    print(f"\nWrote {config.RULE_REPORT_TXT}")
    print(f"Wrote {config.RULE_FINDINGS_JSON}")

    if control_fails:
        print("\nFAILURE: the healthy control case produced findings. "
              "That is a false positive in the checker.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
