"""
NetSage AI - prompt assembly.

The system prompt lives in `prompts/diagnose_prompt.md` (human-readable,
reviewable, version-controlled) rather than in Python. This module pulls
the fenced ``` block under the "## System Prompt" heading out of that file
and builds the per-case user message around it.

Keeping the prompt in Markdown means the same file is both the artefact a
reviewer reads and the thing the code actually sends -- they cannot drift.
"""
from __future__ import annotations

import re
from typing import Any

from app import config

_FALLBACK_SYSTEM_PROMPT = """\
You are NetSage AI, a network troubleshooting assistant for Cisco-style lab
networks. Diagnose from the supplied evidence only, cite a specific line of
the supplied show output, and return a single JSON object with the keys
case_id, root_cause, osi_layer, confidence, evidence, next_command, fix_steps.
Never apply a configuration change; a human reviewer decides."""


class PromptError(RuntimeError):
    pass


def load_system_prompt(path=None) -> str:
    """Read the system prompt out of prompts/diagnose_prompt.md."""
    path = path or config.DIAGNOSE_PROMPT
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PromptError(f"Could not read the diagnosis prompt at {path}: {exc}") from exc

    m = re.search(r"##\s*System Prompt\s*\n+```(?:\w+)?\s*\n(.*?)```", text, re.S | re.I)
    if not m:
        raise PromptError(
            f"{path} does not contain a fenced code block under a '## System Prompt' "
            "heading. The prompt file and the loader must stay in sync.")
    prompt = m.group(1).strip()
    if len(prompt) < 200:
        raise PromptError(f"The system prompt in {path} looks truncated.")
    return prompt


def load_worked_examples(path=None) -> str:
    """Read the few-shot worked examples section, if present."""
    path = path or config.DIAGNOSE_PROMPT
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(r"##\s*Worked Examples\s*\n(.*?)(?=\n##\s|\Z)", text, re.S | re.I)
    return m.group(1).strip() if m else ""


def format_rule_findings(findings: list[dict[str, Any]] | None) -> str:
    """Render the deterministic checker's findings for the prompt."""
    if not findings:
        return "(the deterministic rule checker produced no findings for this case)"
    fails = [f for f in findings if f.get("status") == "FAIL"]
    if not fails:
        skipped = sum(1 for f in findings if f.get("status") == "SKIPPED")
        return (f"The deterministic rule checker found no rule violations "
                f"({len(findings) - skipped} checks passed, {skipped} had insufficient "
                f"evidence to evaluate). Absence of a rule finding does NOT mean the "
                f"network is healthy - the rules cover only six fault families.")
    lines = ["The deterministic rule checker (plain Python, no AI) reported:"]
    for f in fails:
        lines.append(f"  - [{f.get('severity')}] {f.get('check')}: {f.get('message')}")
        if f.get("evidence"):
            lines.append(f"      observed: {f['evidence']}")
    lines.append("Treat these as corroborating evidence. They are reliable where they fire, "
                 "but they cover only six fault families, so they neither confirm nor rule "
                 "out anything outside those.")
    return "\n".join(lines)


def build_user_prompt(case: dict[str, Any],
                      rule_findings: list[dict[str, Any]] | None = None,
                      include_examples: bool = True) -> str:
    """Assemble the per-case user message."""
    parts = []
    if include_examples:
        examples = load_worked_examples()
        if examples:
            parts.append("Reference examples of the expected output shape and evidence-"
                         "citation style:\n\n" + examples + "\n\n---\n")
    parts.append("Now diagnose the following case. Return ONLY the JSON object.\n")
    parts.append(f"case_id: {case.get('case_id', 'UNKNOWN')}")
    parts.append(f"symptom: {case.get('symptom', '').strip()}")
    parts.append(f"topology_note: {case.get('topology_note', '').strip()}")
    parts.append("show_output: |\n" + _indent(case.get("show_output", "").rstrip()))
    parts.append("\nrule_checker_findings:\n" + _indent(format_rule_findings(rule_findings)))
    return "\n".join(parts)


def _indent(text: str, prefix: str = "  ") -> str:
    return "\n".join(prefix + line for line in (text or "").splitlines())
