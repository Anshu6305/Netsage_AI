"""Running a diagnosis, and remembering the result for the session."""
from __future__ import annotations

from typing import Any

from app.ai.pipeline import DiagnosisResult, diagnose_case, prepare_evidence
from app.ai.providers import (AIProvider, ProviderUnavailable, available_providers,
                              get_provider)
from app.rules.checks import run_checks, summarise
from app.services import evidence_service


class DiagnosisUnavailable(RuntimeError):
    """The AI stage could not run. The rule stage may still have."""


def provider_options() -> list[str]:
    return available_providers()


def resolve_provider(name: str | None = None, model: str | None = None) -> AIProvider:
    try:
        return get_provider(name, model or None)
    except ProviderUnavailable as exc:
        raise DiagnosisUnavailable(str(exc)) from exc


def provider_status(name: str) -> dict[str, Any]:
    """Whether a provider is usable, without instantiating a client."""
    from app import config
    if name == "mock":
        return {"ready": True, "is_mock": True,
                "message": "Offline deterministic heuristic engine. Not a language model — "
                           "everything it produces is labelled MOCK."}
    key = "OPENAI_API_KEY" if name == "openai" else "ANTHROPIC_API_KEY"
    if config.env(key):
        return {"ready": True, "is_mock": False,
                "message": f"{key} found in the environment."}
    return {"ready": False, "is_mock": False,
            "message": f"{key} is not set. Copy .env.example to .env and add your key, "
                       f"or use the mock provider."}


def run_rule_checks(case: dict[str, Any]) -> dict[str, Any]:
    """The deterministic stage on its own — no AI, no provider needed.

    Kept separate so the UI can offer 'Run rule checks' as its own button. The
    rules are the part that always works, including when there is no API key,
    no network, or the model returns nonsense.
    """
    case = dict(case)
    case["show_output"] = evidence_service.normalise(case.get("show_output", ""))
    snapshot = prepare_evidence(case)
    findings = run_checks(snapshot)
    return {
        "snapshot": snapshot,
        "findings": findings,
        "summary": summarise(findings),
        "failures": [f for f in findings if f["status"] == "FAIL"],
        "commands": snapshot.parsed_commands,
    }


def run_full_diagnosis(case: dict[str, Any], provider_name: str | None = None,
                       model: str | None = None) -> DiagnosisResult:
    """Rules + AI + validation + evidence grounding, for one case."""
    case = dict(case)
    case["show_output"] = evidence_service.normalise(case.get("show_output", ""))
    provider = resolve_provider(provider_name, model)
    result = diagnose_case(case, provider=provider)
    # Anything the installed SDK refused is recorded on the result so the UI can
    # say so rather than leaving the operator to wonder why temperature had no
    # effect.
    result.provider_settings = provider.describe()
    return result


def top_finding(findings: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The single most severe failure, for a one-line headline."""
    fails = [f for f in findings if f["status"] == "FAIL"]
    if not fails:
        return None
    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}
    return max(fails, key=lambda f: order.get(f["severity"], 0))


def headline(findings: list[dict[str, Any]]) -> str:
    """The rule checker's verdict as one line, in the project's house format."""
    top = top_finding(findings)
    if not top:
        return "No deterministic rule violation found in the supplied evidence."
    return f"[{top['severity'].lower()}] {top['message'].split('.')[0]}."
