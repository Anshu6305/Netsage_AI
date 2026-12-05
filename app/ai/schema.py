"""
NetSage AI - diagnosis schema, JSON extraction and validation.

The model is asked for a single JSON object. Models do not always comply,
so this module is the defensive boundary between "whatever came back" and
"something the rest of the app can rely on":

  extract_json()   pulls the first balanced JSON object out of a response
                   that may be wrapped in prose or a ``` fence
  validate()       checks required keys, coerces types, normalises the
                   confidence and OSI-layer vocabularies
  Diagnosis        the validated result, carrying its own provenance
                   (provider, model, whether it is mock output) plus any
                   validation warnings so the UI can surface them

Nothing here silently invents a value. A missing field becomes a warning
and an explicit "not provided by model" marker, never a plausible guess.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from typing import Any

REQUIRED_FIELDS = ["case_id", "root_cause", "osi_layer", "confidence",
                   "evidence", "next_command", "fix_steps"]

VALID_CONFIDENCE = ("low", "medium", "high")

_LAYER_CANON = {
    "1": "Layer 1", "l1": "Layer 1", "layer1": "Layer 1", "physical": "Layer 1",
    "2": "Layer 2", "l2": "Layer 2", "layer2": "Layer 2", "datalink": "Layer 2",
    "data link": "Layer 2",
    "3": "Layer 3", "l3": "Layer 3", "layer3": "Layer 3", "network": "Layer 3",
    "4": "Layer 4", "l4": "Layer 4", "layer4": "Layer 4", "transport": "Layer 4",
    "7": "Layer 7", "l7": "Layer 7", "layer7": "Layer 7", "application": "Layer 7",
    "3/4": "Layer 3/4", "layer 3/4": "Layer 3/4", "l3/4": "Layer 3/4",
    "1/2": "Layer 1/2", "layer 1/2": "Layer 1/2", "l1/2": "Layer 1/2",
}

NOT_PROVIDED = "(not provided by the model)"


class DiagnosisError(Exception):
    """Raised when a model response cannot be turned into a Diagnosis."""


@dataclass
class Diagnosis:
    case_id: str
    root_cause: str
    osi_layer: str
    confidence: str
    evidence: str
    next_command: str
    fix_steps: list[str] = field(default_factory=list)

    # provenance / diagnostics -- never presented as model content
    provider: str = "unknown"
    model: str = "unknown"
    is_mock: bool = False
    warnings: list[str] = field(default_factory=list)
    raw_response: str = ""
    latency_ms: int = 0
    evidence_grounded: bool | None = None
    evidence_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def provenance_label(self) -> str:
        if self.is_mock:
            return f"MOCK / offline heuristic ({self.model}) - not a language model result"
        return f"model-generated ({self.provider}:{self.model})"


# ------------------------------------------------------------- extraction
def extract_json(text: str) -> dict[str, Any]:
    """Pull the first balanced JSON object out of a model response."""
    if not text or not text.strip():
        raise DiagnosisError("Model returned an empty response.")

    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S | re.I)
    candidates = []
    if fenced:
        candidates.append(fenced.group(1).strip())
    candidates.append(text.strip())

    for candidate in candidates:
        start = candidate.find("{")
        if start == -1:
            continue
        depth, in_string, escaped = 0, False, False
        for i, ch in enumerate(candidate[start:], start=start):
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    blob = candidate[start:i + 1]
                    try:
                        # strict=False tolerates raw control characters
                        # inside strings, which models emit fairly often.
                        parsed = json.loads(blob, strict=False)
                    except json.JSONDecodeError:
                        break
                    if isinstance(parsed, dict):
                        return parsed
                    break
    raise DiagnosisError(
        "No valid JSON object found in the model response. "
        f"First 200 characters were: {text.strip()[:200]!r}")


# ------------------------------------------------------------- validation
def _canon_layer(value: str) -> tuple[str, str | None]:
    raw = str(value or "").strip()
    if not raw:
        return NOT_PROVIDED, "osi_layer was missing"
    key = raw.lower().replace("layer", "").strip().replace(" ", "") or raw.lower()
    if raw.lower() in _LAYER_CANON:
        return _LAYER_CANON[raw.lower()], None
    if key in _LAYER_CANON:
        return _LAYER_CANON[key], None
    if re.match(r"^Layer\s+\d(?:/\d)?$", raw, re.I):
        return "Layer " + raw.split()[-1], None
    return raw, f"osi_layer {raw!r} is outside the expected vocabulary"


def validate(payload: dict[str, Any], case_id: str = "",
             provider: str = "unknown", model: str = "unknown",
             is_mock: bool = False, raw: str = "") -> Diagnosis:
    """Turn a parsed JSON payload into a Diagnosis, recording warnings."""
    warnings: list[str] = []

    if not isinstance(payload, dict):
        raise DiagnosisError(f"Expected a JSON object, got {type(payload).__name__}.")

    missing = [f for f in REQUIRED_FIELDS if f not in payload]
    for f in missing:
        warnings.append(f"required field '{f}' was missing from the model response")

    got_case = str(payload.get("case_id") or "").strip()
    if case_id and got_case and got_case != case_id:
        warnings.append(
            f"model returned case_id {got_case!r} but the case submitted was {case_id!r}")
    resolved_case = case_id or got_case or "UNKNOWN"

    root_cause = str(payload.get("root_cause") or "").strip() or NOT_PROVIDED
    if root_cause is NOT_PROVIDED or root_cause == NOT_PROVIDED:
        warnings.append("root_cause was empty")

    layer, layer_warning = _canon_layer(payload.get("osi_layer", ""))
    if layer_warning:
        warnings.append(layer_warning)

    confidence = str(payload.get("confidence") or "").strip().lower()
    if confidence not in VALID_CONFIDENCE:
        # numeric confidences are common; map them onto the band vocabulary
        m = re.match(r"^([01](?:\.\d+)?|\d{1,3})\s*%?$", confidence)
        if m:
            value = float(m.group(1))
            value = value / 100 if value > 1 else value
            mapped = "high" if value >= 0.75 else "medium" if value >= 0.45 else "low"
            warnings.append(
                f"confidence {confidence!r} was numeric; mapped to '{mapped}'")
            confidence = mapped
        else:
            warnings.append(
                f"confidence {confidence!r} is not one of low/medium/high; "
                "treated as 'low' so a human looks at it")
            confidence = "low"

    evidence = str(payload.get("evidence") or "").strip()
    if not evidence:
        warnings.append("evidence was empty - the diagnosis is not evidence-backed")
        evidence = NOT_PROVIDED

    next_command = str(payload.get("next_command") or "").strip() or NOT_PROVIDED
    if next_command == NOT_PROVIDED:
        warnings.append("next_command was empty")

    raw_steps = payload.get("fix_steps", [])
    if isinstance(raw_steps, str):
        warnings.append("fix_steps came back as a string; split into lines")
        raw_steps = [s.strip(" -*\t") for s in raw_steps.splitlines() if s.strip()]
    if not isinstance(raw_steps, list):
        warnings.append(f"fix_steps had unusable type {type(raw_steps).__name__}")
        raw_steps = []
    fix_steps = [str(s).strip() for s in raw_steps if str(s).strip()]
    if not fix_steps:
        warnings.append("fix_steps was empty - no remediation was proposed")

    return Diagnosis(
        case_id=resolved_case, root_cause=root_cause, osi_layer=layer,
        confidence=confidence, evidence=evidence, next_command=next_command,
        fix_steps=fix_steps, provider=provider, model=model, is_mock=is_mock,
        warnings=warnings, raw_response=raw,
    )


# ------------------------------------------------- evidence-grounding check
_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "and", "or", "to", "of", "in",
    "on", "for", "with", "that", "this", "it", "its", "as", "at", "by", "from",
    "not", "no", "so", "but", "be", "been", "has", "have", "had", "show", "shows",
    "reports", "output", "command", "case", "does", "do", "which", "there",
}
_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9\./:_\-]*")


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN_RE.findall(text or "")
            if len(t) > 2 and t.lower() not in _STOPWORDS}


def check_evidence_grounding(diagnosis: Diagnosis, show_output: str,
                             min_overlap: float = 0.30) -> Diagnosis:
    """Verify the model's `evidence` field actually reflects the supplied output.

    This is a *heuristic* corroboration signal, not proof. It measures how
    much of the evidence string's distinctive vocabulary appears in the
    real capture. A low score is surfaced to the reviewer as a warning; it
    never silently rewrites or rejects the diagnosis.
    """
    ev_tokens = _tokens(diagnosis.evidence)
    out_tokens = _tokens(show_output)
    if not ev_tokens:
        diagnosis.evidence_grounded = False
        diagnosis.evidence_note = "No evidence text to check."
        return diagnosis
    if not out_tokens:
        diagnosis.evidence_grounded = None
        diagnosis.evidence_note = "No show output supplied; grounding cannot be assessed."
        return diagnosis

    overlap = ev_tokens & out_tokens
    ratio = len(overlap) / len(ev_tokens)
    diagnosis.evidence_grounded = ratio >= min_overlap
    diagnosis.evidence_note = (
        f"{len(overlap)}/{len(ev_tokens)} distinctive terms in the model's evidence "
        f"field also appear in the supplied show output ({ratio:.0%} overlap; "
        f"threshold {min_overlap:.0%}).")
    if not diagnosis.evidence_grounded:
        diagnosis.warnings.append(
            "evidence field has low overlap with the supplied show output - "
            "the citation may not be grounded in this case's actual evidence")
    return diagnosis
