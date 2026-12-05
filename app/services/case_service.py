"""Case loading, searching and description."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app import config

PROVENANCE_LABEL = {
    "verified_packet_tracer": "Verified Packet Tracer capture",
    "reproducible_lab_scenario": "Reproducible lab scenario",
    "synthetic_evaluation": "Synthetic evaluation case",
}

PROVENANCE_BLURB = {
    "verified_packet_tracer":
        "Built and broken in a real Cisco Packet Tracer session. The command output was "
        "transcribed from screenshots of that session, which are included with the case.",
    "reproducible_lab_scenario":
        "Authored for this project. The topology and the fault are both supported by Packet "
        "Tracer, so this case can be rebuilt and confirmed independently — but the output "
        "below was written, not captured.",
    "synthetic_evaluation":
        "Authored for this project and NOT reproducible in Packet Tracer. The fault is real "
        "but the evidence is in the style of a platform Packet Tracer does not emulate. Used "
        "to evaluate the pipeline, not to demonstrate a lab.",
}

PROVENANCE_ICON = {
    "verified_packet_tracer": "🟢",
    "reproducible_lab_scenario": "🔵",
    "synthetic_evaluation": "⚪",
}


class CaseNotFound(KeyError):
    pass


@lru_cache(maxsize=1)
def _load() -> tuple[dict[str, Any], ...]:
    if not config.CASES_JSON.exists():
        return ()
    return tuple(json.loads(config.CASES_JSON.read_text(encoding="utf-8")))


def reload_cases() -> None:
    """Drop the cache — used after a dataset rebuild."""
    _load.cache_clear()


def all_cases() -> list[dict[str, Any]]:
    return [dict(c) for c in _load()]


def case_ids() -> list[str]:
    return [c["case_id"] for c in _load()]


def get_case(case_id: str) -> dict[str, Any]:
    for c in _load():
        if c["case_id"] == case_id:
            return dict(c)
    raise CaseNotFound(f"No case with id {case_id!r}")


def blank_case(case_id: str = "") -> dict[str, Any]:
    return {
        "case_id": case_id, "category": "Custom", "severity": "Medium",
        "difficulty": "moderate", "osi_layer": "", "concept_tag": "Ad-hoc case",
        "symptom": "", "topology_note": "", "show_output": "", "expected_fault": "",
        "next_command": "", "expected_fix": "", "verification_command": "",
        "expected_verification": "", "provenance": "user_supplied",
    }


def search(query: str) -> list[dict[str, Any]]:
    q = (query or "").strip().lower()
    if not q:
        return all_cases()
    fields = ("case_id", "category", "concept_tag", "symptom", "topology_note",
              "expected_fault", "severity", "provenance")
    return [c for c in all_cases()
            if any(q in str(c.get(f, "")).lower() for f in fields)]


def filter_cases(category: str | None = None, severity: str | None = None,
                 provenance: str | None = None,
                 query: str = "") -> list[dict[str, Any]]:
    rows = search(query)
    if category and category != "All":
        rows = [c for c in rows if c["category"] == category]
    if severity and severity != "All":
        rows = [c for c in rows if c["severity"] == severity]
    if provenance and provenance != "All":
        rows = [c for c in rows if c.get("provenance") == provenance]
    return rows


def categories() -> list[str]:
    return sorted({c["category"] for c in _load()})


def severities() -> list[str]:
    order = ["Critical", "High", "Medium", "Low", "Info"]
    present = {c["severity"] for c in _load()}
    return [s for s in order if s in present] + sorted(present - set(order))


def provenance_tiers() -> list[str]:
    order = ["verified_packet_tracer", "reproducible_lab_scenario", "synthetic_evaluation"]
    present = {c.get("provenance", "?") for c in _load()}
    return [p for p in order if p in present] + sorted(present - set(order))


def is_real(case: dict[str, Any]) -> bool:
    return case.get("provenance") == "verified_packet_tracer"


def provenance_label(case: dict[str, Any]) -> str:
    tier = case.get("provenance", "")
    return PROVENANCE_LABEL.get(tier, tier or "unknown")


def provenance_blurb(case: dict[str, Any]) -> str:
    return PROVENANCE_BLURB.get(case.get("provenance", ""), "")


def screenshots_for(case: dict[str, Any]) -> list[Path]:
    """Screenshot paths for a real-lab case, in manifest order."""
    rel = case.get("screenshot_dir")
    if not rel:
        return []
    folder = config.PROJECT_ROOT / rel
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.png"))


def lab_spec_path(case: dict[str, Any]) -> Path | None:
    path = config.DATA_DIR / "reproducible_labs" / case["case_id"] / "README.md"
    return path if path.exists() else None


def real_case_folder(case: dict[str, Any]) -> Path | None:
    rel = case.get("lab_folder")
    if not rel:
        return None
    folder = config.PROJECT_ROOT / rel
    return folder if folder.is_dir() else None


def baseline_output(case: dict[str, Any]) -> str:
    """The healthy control capture, where a case has one."""
    return case.get("baseline_output", "")


def dataset_summary() -> dict[str, Any]:
    cases = _load()
    by_cat: dict[str, int] = {}
    by_sev: dict[str, int] = {}
    by_prov: dict[str, int] = {}
    for c in cases:
        by_cat[c["category"]] = by_cat.get(c["category"], 0) + 1
        by_sev[c["severity"]] = by_sev.get(c["severity"], 0) + 1
        by_prov[c.get("provenance", "?")] = by_prov.get(c.get("provenance", "?"), 0) + 1
    return {
        "total": len(cases),
        "by_category": by_cat,
        "by_severity": by_sev,
        "by_provenance": by_prov,
        "categories_covered": len(by_cat),
        "verified_real_cases": by_prov.get("verified_packet_tracer", 0),
    }
