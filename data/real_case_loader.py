"""
NetSage AI - loader for verified real-lab cases.

Cases under `data/real_lab_cases/<case_id>/` are the only ones in this project
that carry `provenance = verified_packet_tracer`. Each is a folder holding:

    metadata.json   the machine-readable case record
    evidence/       command output transcribed verbatim from the session
    screenshots/    the original images, plus MANIFEST.md
    README.md       the human write-up
    lab_spec.md     the eight-section reproducible specification

This loader turns those folders into dataset rows so a real case flows through
exactly the same pipeline as an authored one - same parser, same rule checks,
same prompt, same review workflow. Nothing about a real case is special-cased
downstream, which is the point: if it needed special handling, the pipeline
would not really be diagnosing it.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REAL_CASES_DIR = Path(__file__).resolve().parent / "real_lab_cases"


class RealCaseError(RuntimeError):
    pass


def _read(base: Path, rel: str) -> str:
    path = base / rel
    if not path.exists():
        raise RealCaseError(f"{base.name}: metadata references missing file {rel}")
    return path.read_text(encoding="utf-8")


def _strip_banner(text: str) -> str:
    """Drop the leading `!` provenance banner from an evidence file.

    The banner documents where the capture came from; it is not device output
    and must not be fed to the parser or the model as if it were.
    """
    lines = text.splitlines()
    out, in_banner = [], True
    for line in lines:
        if in_banner and (line.startswith("!") or not line.strip()):
            continue
        in_banner = False
        out.append(line)
    return "\n".join(out).strip()


def load_real_case(folder: Path) -> dict[str, Any]:
    """Build a dataset row from one real-lab case folder."""
    meta_path = folder / "metadata.json"
    if not meta_path.exists():
        raise RealCaseError(f"{folder.name}: no metadata.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    evidence_files = meta.get("evidence_files", {})
    broken = evidence_files.get("broken_state")
    if not broken:
        raise RealCaseError(f"{folder.name}: metadata has no evidence_files.broken_state")

    show_output = _strip_banner(_read(folder, broken))
    baseline = evidence_files.get("healthy_baseline")
    support = evidence_files.get("switch_support")

    topology = (
        f"{meta['devices'][0]['name']} ({meta['devices'][0]['model']}) "
        f"{meta['devices'][0]['interfaces'][0]['name']} is "
        f"{meta['devices'][0]['interfaces'][0]['ip']}/"
        f"{meta['devices'][0]['interfaces'][0]['mask']} and acts as both default "
        f"gateway and DHCP server for the segment. {meta.get('cabling','')} "
        f"There is no separate DHCP server and no relay in this topology."
    ) if meta.get("devices") else meta.get("topology_note", "")

    row: dict[str, Any] = {
        "case_id": meta["case_id"],
        "category": meta["category"],
        "severity": meta["severity"],
        "difficulty": meta.get("difficulty", "moderate"),
        "osi_layer": meta["osi_layer"],
        "concept_tag": meta["concept_tag"],
        "symptom": meta["observed_symptom"],
        "topology_note": topology,
        "show_output": show_output,
        "expected_fault": meta["expected_diagnosis"],
        "next_command": meta.get("next_command", "show ip dhcp server statistics"),
        "expected_fix": meta["expected_fix"],
        "verification_command": meta["verification_command"],
        "expected_verification": meta["expected_verification"],
        "provenance": meta.get("provenance", "verified_packet_tracer"),
        "source": meta.get("provenance", "verified_packet_tracer"),
        "lab_folder": f"data/real_lab_cases/{folder.name}",
        "screenshot_dir": f"data/real_lab_cases/{folder.name}/screenshots",
        "screenshot_count": meta.get("screenshot_count", 0),
        "pkt_file_available": meta.get("pkt_file_available", False),
    }
    if baseline:
        row["baseline_output"] = _strip_banner(_read(folder, baseline))
    if support:
        row["supporting_output"] = _strip_banner(_read(folder, support))
    if meta.get("expected_rule_finding"):
        row["expected_rule_finding"] = meta["expected_rule_finding"]
    return row


def load_all_real_cases(base: Path | None = None) -> list[dict[str, Any]]:
    base = base or REAL_CASES_DIR
    if not base.exists():
        return []
    rows = []
    for folder in sorted(p for p in base.iterdir() if p.is_dir()):
        if (folder / "metadata.json").exists():
            rows.append(load_real_case(folder))
    return rows
