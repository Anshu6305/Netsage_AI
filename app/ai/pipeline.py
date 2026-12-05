"""
NetSage AI - the diagnosis pipeline.

    Case input
        v
    Evidence preparation      (parse the show capture)
        v
    Rule-based checks         (deterministic Python, no AI)
        v
    AI diagnosis              (provider abstraction)
        v
    Structured JSON           (extract + validate + repair)
        v
    Evidence validation       (is the citation grounded in the capture?)
        v
    -> handed to human review (accept / edit / reject)

The pipeline never applies a configuration change and never marks a
diagnosis final. It returns a recommendation plus everything a reviewer
needs to judge it.
"""
from __future__ import annotations

import time
import traceback
from dataclasses import dataclass, field, asdict
from typing import Any

from app import config
from app.ai import prompt as prompt_mod
from app.ai.providers import (AIProvider, ProviderCallFailed, ProviderUnavailable,
                              get_provider)
from app.ai.schema import (Diagnosis, DiagnosisError, check_evidence_grounding,
                           extract_json, validate)
from app.rules.checks import run_checks, summarise
from app.rules.parsers import Snapshot, parse_show_output


@dataclass
class DiagnosisResult:
    case_id: str
    ok: bool
    diagnosis: Diagnosis | None = None
    rule_findings: list[dict[str, Any]] = field(default_factory=list)
    rule_summary: dict[str, int] = field(default_factory=dict)
    snapshot: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    error_type: str = ""
    provider: str = ""
    model: str = ""
    is_mock: bool = False
    latency_ms: int = 0
    timestamp: str = ""
    provider_settings: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["diagnosis"] = self.diagnosis.to_dict() if self.diagnosis else None
        return d


def prepare_evidence(case: dict[str, Any]) -> Snapshot:
    """Parse a case's raw `show` capture into a structured snapshot."""
    snap = parse_show_output(
        case.get("show_output", ""),
        snapshot_id=f"SNAP-{case.get('case_id', 'ADHOC')}",
        related_case_id=case.get("case_id"),
        description=case.get("concept_tag", ""),
    )
    expected = case.get("expected_routes")
    if isinstance(expected, dict):
        snap.expected_routes = expected
    return snap


def diagnose_case(case: dict[str, Any], provider: AIProvider | None = None,
                  include_passes: bool = True) -> DiagnosisResult:
    """Run one case end-to-end through rules + AI + validation."""
    case_id = str(case.get("case_id") or "ADHOC")
    started = time.time()
    result = DiagnosisResult(case_id=case_id, ok=False,
                             timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"))

    # ---- 1/2. evidence preparation + deterministic checks
    try:
        snapshot = prepare_evidence(case)
        findings = run_checks(snapshot, include_passes=include_passes)
        result.snapshot = snapshot.to_dict()
        result.rule_findings = findings
        result.rule_summary = summarise(findings)
    except Exception as exc:
        result.error = f"Evidence preparation failed: {exc}"
        result.error_type = type(exc).__name__
        return result

    # ---- 3. AI diagnosis
    try:
        provider = provider or get_provider()
    except ProviderUnavailable as exc:
        result.error = str(exc)
        result.error_type = "ProviderUnavailable"
        return result

    result.provider, result.model, result.is_mock = (
        provider.name, provider.model, provider.is_mock)

    try:
        system_prompt = prompt_mod.load_system_prompt()
    except prompt_mod.PromptError as exc:
        system_prompt = prompt_mod._FALLBACK_SYSTEM_PROMPT
        result.error = f"(non-fatal) {exc}"

    user_prompt = prompt_mod.build_user_prompt(case, findings)
    context = {
        "case_id": case_id,
        "symptom": case.get("symptom", ""),
        "topology_note": case.get("topology_note", ""),
        "show_output": case.get("show_output", ""),
        "rule_findings": findings,
    }

    call_start = time.time()
    try:
        raw = provider.complete(system_prompt, user_prompt, context)
    except ProviderCallFailed as exc:
        result.error = str(exc)
        result.error_type = "ProviderCallFailed"
        result.latency_ms = int((time.time() - call_start) * 1000)
        return result
    except Exception as exc:
        result.error = f"Unexpected provider error: {exc}\n{traceback.format_exc(limit=2)}"
        result.error_type = type(exc).__name__
        return result
    latency = int((time.time() - call_start) * 1000)

    # ---- 4. structured JSON
    try:
        payload = extract_json(raw)
        diagnosis = validate(payload, case_id=case_id, provider=provider.name,
                             model=provider.model, is_mock=provider.is_mock, raw=raw)
    except DiagnosisError as exc:
        result.error = str(exc)
        result.error_type = "DiagnosisError"
        result.latency_ms = latency
        return result

    # ---- 5. evidence validation
    diagnosis = check_evidence_grounding(diagnosis, case.get("show_output", ""))
    diagnosis.latency_ms = latency

    result.diagnosis = diagnosis
    result.latency_ms = int((time.time() - started) * 1000)
    result.ok = True
    return result


def diagnose_batch(cases: list[dict[str, Any]], provider: AIProvider | None = None,
                   progress=None) -> list[DiagnosisResult]:
    """Run a list of cases. A failure on one case never aborts the batch."""
    provider = provider or get_provider()
    results: list[DiagnosisResult] = []
    for i, case in enumerate(cases, start=1):
        results.append(diagnose_case(case, provider=provider))
        if progress:
            progress(i, len(cases), results[-1])
    return results
