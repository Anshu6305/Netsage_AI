#!/usr/bin/env python3
"""
NetSage AI - case dataset builder.

Merges `data/case_source.json` (the authored case content) with
`data/case_enrichment.py` (fix/verify metadata and additional evidence)
and writes the canonical dataset:

    data/cases.csv               flat dataset, one row per case
    data/cases.json              same data, nested (expected_routes intact)
    data/show_outputs/<id>.txt   each case's full `show` capture as a file
    data/snapshots/snapshots.json  parsed snapshots for the rule checker
    data/snapshots/control_case.json  the healthy control case

Run:  python3 data/build_cases.py

DATA PROVENANCE
---------------
Every case in this dataset is SYNTHETIC: authored by the project team to
mirror the structure, addressing and command output of genuine CCNA /
Packet Tracer lab faults. None of it was captured from a running device or
extracted from a .pkt file. See docs/PACKET_TRACER.md for the full
statement and for how to substitute real captures.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from case_enrichment import ENRICHMENT, CONTROL_CASE, provenance_for  # noqa: E402
from real_case_loader import load_all_real_cases  # noqa: E402
from app.rules.parsers import parse_show_output  # noqa: E402
from app import config  # noqa: E402

FIELDNAMES = [
    "case_id", "category", "severity", "difficulty", "osi_layer", "concept_tag",
    "symptom", "topology_note", "show_output", "expected_fault",
    "next_command", "expected_fix", "verification_command", "expected_verification",
    "provenance", "source",
]

PROVENANCE_TIERS = (
    "verified_packet_tracer",
    "reproducible_lab_scenario",
    "synthetic_evaluation",
)


def build() -> list[dict]:
    source = json.loads((HERE / "case_source.json").read_text(encoding="utf-8"))
    cases: list[dict] = []
    for src in source:
        cid = src["case_id"]
        extra = ENRICHMENT.get(cid)
        if extra is None:
            raise SystemExit(f"No enrichment entry for {cid} in case_enrichment.py")

        show_output = src["show_output"]
        if extra.get("extra_evidence"):
            show_output = show_output.rstrip() + "\n" + extra["extra_evidence"].strip()

        provenance, reproduction_note = provenance_for(cid)
        case = {
            "case_id": cid,
            "category": src["category"],
            "severity": src["severity"],
            "difficulty": extra.get("difficulty", "moderate"),
            "osi_layer": src["osi_layer"],
            "concept_tag": src["concept_tag"],
            "symptom": src["symptom"],
            "topology_note": src["topology_note"],
            "show_output": show_output,
            "expected_fault": src["expected_fault"],
            "next_command": extra["next_command"],
            "expected_fix": extra["expected_fix"],
            "verification_command": extra["verification_command"],
            "expected_verification": extra["expected_verification"],
            "provenance": provenance,
            "reproduction_note": reproduction_note,
            # `source` is kept as an alias of `provenance` so anything written
            # against the earlier schema keeps working.
            "source": provenance,
        }
        if extra.get("expected_routes"):
            case["expected_routes"] = extra["expected_routes"]
        cases.append(case)

    # Real, screenshot-backed lab cases lead the dataset.
    real = load_all_real_cases()
    for row in real:
        row.setdefault("reproduction_note",
                       "Captured from a real Packet Tracer session; see the case's "
                       "lab_spec.md to rebuild it.")
    return real + cases


def validate(cases: list[dict]) -> list[str]:
    """Structural validation. Returns a list of problems (empty == good)."""
    problems: list[str] = []
    if len(cases) < config.MIN_CASES:
        problems.append(f"only {len(cases)} cases, minimum is {config.MIN_CASES}")

    seen: set[str] = set()
    for c in cases:
        cid = c["case_id"]
        if cid in seen:
            problems.append(f"duplicate case_id {cid}")
        seen.add(cid)
        for field in FIELDNAMES:
            if field == "source":
                continue
            if not str(c.get(field, "")).strip():
                problems.append(f"{cid}: empty required field '{field}'")
        if c["symptom"] == c["topology_note"]:
            problems.append(f"{cid}: symptom and topology_note are identical")
        # a symptom describes an observed failure; a topology note describes wiring
        if len(c["show_output"].strip()) < 40:
            problems.append(f"{cid}: show_output looks too short to be usable evidence")

    for c in cases:
        tier = c.get("provenance")
        if tier not in PROVENANCE_TIERS:
            problems.append(f"{c['case_id']}: unknown provenance tier {tier!r}")
        if tier == "verified_packet_tracer" and not c.get("lab_folder"):
            problems.append(
                f"{c['case_id']}: claims verified_packet_tracer provenance but has no "
                f"real_lab_cases folder backing it")

    covered = {c["category"] for c in cases}
    for cat in config.REQUIRED_CATEGORIES:
        if cat not in covered:
            problems.append(f"required category '{cat}' has no cases")
    for cat in config.REQUIRED_CATEGORIES:
        n = sum(1 for c in cases if c["category"] == cat)
        if n < 4:
            problems.append(f"category '{cat}' has only {n} cases (4 preferred)")
    return problems


def main() -> int:
    cases = build()
    problems = validate(cases)

    # ---- cases.csv / cases.json
    csv_path = HERE / "cases.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        for c in cases:
            writer.writerow(c)
    (HERE / "cases.json").write_text(
        json.dumps(cases, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---- one evidence file per case
    out_dir = HERE / "show_outputs"
    out_dir.mkdir(exist_ok=True)
    for stale in out_dir.glob("*.txt"):
        stale.unlink()
    for c in cases:
        header = (f"! NetSage AI evidence capture -- {c['case_id']} "
                  f"({c['category']} / {c['concept_tag']})\n"
                  f"! SYNTHETIC lab scenario, authored for this project. "
                  f"Not captured from a live device.\n!\n")
        (out_dir / f"{c['case_id']}.txt").write_text(
            header + c["show_output"] + "\n", encoding="utf-8")

    # ---- parsed snapshots for the rule checker
    snap_dir = HERE / "snapshots"
    snap_dir.mkdir(exist_ok=True)
    snapshots = []
    for c in cases:
        snap = parse_show_output(
            c["show_output"], snapshot_id=f"SNAP-{c['case_id']}",
            related_case_id=c["case_id"], description=c["concept_tag"])
        snap.expected_routes = c.get("expected_routes", {})
        snapshots.append(snap.to_dict())
    (snap_dir / "snapshots.json").write_text(
        json.dumps(snapshots, indent=2), encoding="utf-8")
    (snap_dir / "control_case.json").write_text(
        json.dumps(CONTROL_CASE, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---- report
    by_cat: dict[str, int] = {}
    by_prov: dict[str, int] = {}
    for c in cases:
        by_cat[c["category"]] = by_cat.get(c["category"], 0) + 1
        by_prov[c["provenance"]] = by_prov.get(c["provenance"], 0) + 1
    print(f"Wrote {len(cases)} cases -> {csv_path}")
    print("By category:  ", json.dumps(by_cat, sort_keys=True))
    print("By provenance:", json.dumps(by_prov, sort_keys=True))
    print(f"Wrote {len(cases)} evidence files -> {out_dir}")
    print(f"Wrote {len(snapshots)} parsed snapshots -> {snap_dir/'snapshots.json'}")
    if problems:
        print("\nVALIDATION PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("\nValidation: OK (all required fields present, all 8 categories covered)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
