"""
Shared UI helpers for the NetSage AI Streamlit app.

Every page imports `bootstrap()` first (it puts the project root on sys.path,
because Streamlit runs each page as its own top-level script) and then uses
the render helpers here. No business logic lives in this module or in any
page — that is all in `app/services/`.
"""
from __future__ import annotations

import sys
from pathlib import Path


def bootstrap() -> None:
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))


bootstrap()

import streamlit as st  # noqa: E402

from app import config  # noqa: E402
from app.services import case_service, diagnosis_service, review_service  # noqa: E402

SEV_ICON = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🔵", "INFO": "⚪"}
STATUS_ICON = {"FAIL": "❌", "PASS": "✅", "SKIPPED": "➖"}
DECISION_ICON = {"Accepted": "✅", "Edited": "✏️", "Rejected": "⛔"}


def page(title: str, icon: str = "🛰️") -> None:
    st.set_page_config(page_title=f"NetSage AI — {title}", page_icon=icon,
                       layout="wide")


def sidebar() -> dict:
    """The shared sidebar. Returns the provider/reviewer selections."""
    with st.sidebar:
        st.markdown("### 🛰️ NetSage AI")
        st.caption("AI-assisted Cisco troubleshooting with mandatory human review")
        st.divider()

        st.markdown("**AI provider**")
        providers = diagnosis_service.provider_options()
        default = config.PROVIDER if config.PROVIDER in providers else providers[0]
        provider = st.selectbox("Provider", providers, index=providers.index(default),
                                key="provider_name", label_visibility="collapsed")
        status = diagnosis_service.provider_status(provider)
        if status["is_mock"]:
            st.warning(status["message"], icon="⚠️")
        elif status["ready"]:
            st.success(status["message"], icon="🔑")
        else:
            st.error(status["message"], icon="🔑")
        model = st.text_input("Model", value=config.MODEL if provider == config.PROVIDER
                              else "", key="model_override",
                              placeholder=config.DEFAULT_MODELS.get(provider, ""),
                              help="Leave blank for the provider's default model.")
        dropped = st.session_state.get("unsupported_params") or []
        if dropped:
            st.caption(
                f"Note: your installed SDK does not accept {', '.join(dropped)}, so "
                f"{'it was' if len(dropped) == 1 else 'they were'} not sent. "
                "The diagnosis is otherwise unaffected.")

        st.divider()
        st.markdown("**Reviewer**")
        reviewer = st.text_input("Your name", key="reviewer_name",
                                 placeholder="e.g. Anshuman Routray",
                                 label_visibility="collapsed")
        if not reviewer:
            st.caption("Required to record a decision — reviews are attributable "
                       "on purpose.")

        st.divider()
        counts = review_service.counts()
        summary = case_service.dataset_summary()
        c1, c2 = st.columns(2)
        c1.metric("Cases", summary["total"])
        c2.metric("Reviewed", counts["human"])
        if counts["awaiting"]:
            st.caption(f"⏳ {counts['awaiting']} case(s) staged and awaiting a human "
                       f"decision — see **Human Review**.")
        st.caption("Case → Evidence → Rule check → AI → Review → Fix → Verify")

    return {"provider": provider, "model": model, "reviewer": reviewer}


def provenance_badge(case: dict) -> None:
    tier = case.get("provenance", "")
    icon = case_service.PROVENANCE_ICON.get(tier, "⚪")
    label = case_service.provenance_label(case)
    blurb = case_service.provenance_blurb(case)
    if tier == "verified_packet_tracer":
        st.success(f"{icon} **{label}** — {blurb}", icon="📸")
    elif tier == "synthetic_evaluation":
        st.warning(f"{icon} **{label}** — {blurb}")
    elif blurb:
        st.info(f"{icon} **{label}** — {blurb}")


def render_rule_findings(findings: list[dict], expanded: bool = True) -> None:
    """The deterministic findings panel."""
    fails = [f for f in findings if f["status"] == "FAIL"]
    header = (f"Rule-based findings — {len(fails)} violation(s)"
              if fails else "Rule-based findings — no violations")
    with st.expander(header, expanded=expanded):
        st.caption("Deterministic Python checks. No AI involved at any point. "
                   "`SKIPPED` means the evidence needed was not supplied — it is not "
                   "the same as a pass.")
        if not fails:
            st.info("No rule violation found. These checks cover a fixed set of fault "
                    "families, so this is not a clean bill of health.")
        for f in findings:
            if f["status"] != "FAIL":
                continue
            st.markdown(
                f"{STATUS_ICON['FAIL']} {SEV_ICON.get(f['severity'],'')} "
                f"**`{f['check']}`** · {f['severity']}  \n{f['message']}")
            st.code(f["evidence"], language="text")
        others = [f for f in findings if f["status"] != "FAIL"]
        if others:
            st.markdown("---")
            st.caption("Checks that did not fire:")
            for f in others:
                st.markdown(f"{STATUS_ICON.get(f['status'],'')} `{f['check']}` — "
                            f"*{f['status'].lower()}*: {f['message']}")


def render_diagnosis(d, case: dict | None = None) -> None:
    """The AI diagnosis panel."""
    if d.is_mock:
        st.warning(
            f"**MOCK / TEST MODE** — produced by the offline deterministic heuristic "
            f"engine (`{d.model}`). This is **not** a language model and must not be "
            f"reported as one.", icon="⚠️")
    else:
        st.info(f"Model-generated by `{d.provider}:{d.model}` · {d.latency_ms} ms",
                icon="🤖")

    st.markdown("#### Root cause")
    st.markdown(f"### {d.root_cause}")

    c1, c2, c3 = st.columns(3)
    c1.metric("OSI layer", d.osi_layer)
    c2.metric("Confidence", d.confidence.upper())
    c3.metric("Evidence grounded",
              "Yes" if d.evidence_grounded else "No" if d.evidence_grounded is False
              else "n/a")

    st.markdown("#### Evidence cited")
    st.info(d.evidence)
    if d.evidence_grounded is False:
        st.error(f"⚠️ **Evidence grounding check FAILED.** {d.evidence_note} The citation "
                 f"may not come from this case's capture — treat this diagnosis with "
                 f"suspicion.")
    elif d.evidence_grounded:
        st.success(f"✅ Evidence grounding check passed. {d.evidence_note}")

    st.markdown("#### Next diagnostic command")
    st.code(d.next_command, language="text")

    st.markdown("#### Recommended fix steps")
    st.caption("⚠️ **RECOMMENDED only.** NetSage AI has not applied — and cannot apply — "
               "anything to any device. A human runs these and records the outcome on "
               "the Verification page.")
    for i, step in enumerate(d.fix_steps, start=1):
        st.markdown(f"{i}. {step}")

    if d.warnings:
        with st.expander(f"⚠️ {len(d.warnings)} response-validation warning(s)"):
            for w in d.warnings:
                st.markdown(f"- {w}")


def render_evidence_panel(text: str, case: dict | None = None) -> None:
    """The exact evidence supplied, plus what the parser recognised."""
    from app.services import evidence_service
    st.markdown("#### Evidence supplied")
    if case and case_service.is_real(case):
        st.caption("📸 Transcribed verbatim from screenshots of a real Packet Tracer "
                   "session. See the case's screenshot manifest.")
    st.code(text or "(none)", language="text")
    info = evidence_service.describe(text)
    c1, c2, c3 = st.columns(3)
    c1.metric("Lines", info["lines"])
    c2.metric("Commands recognised", info["command_count"])
    c3.metric("Interfaces parsed", info["interfaces"])
    if info["commands"]:
        st.caption("Recognised: " + " · ".join(f"`{c}`" for c in info["commands"]))
    elif text:
        st.caption("No Cisco command prompts were recognised in this text. The rule "
                   "checker will report most checks as SKIPPED.")


def render_screenshots(case: dict) -> None:
    shots = case_service.screenshots_for(case)
    if not shots:
        return
    with st.expander(f"📸 Packet Tracer screenshots ({len(shots)})", expanded=False):
        manifest = (config.PROJECT_ROOT / case["screenshot_dir"] / "MANIFEST.md")
        if manifest.exists():
            st.caption("Original images from the capture session, renamed descriptively. "
                       "Full manifest in the case folder.")
        names = [p.stem for p in shots]
        chosen = st.selectbox("Screenshot", names, key=f"shot_{case['case_id']}")
        path = next(p for p in shots if p.stem == chosen)
        st.image(str(path), caption=path.name)


def nav_link(target: str, label: str, icon: str = "") -> None:
    """A link to another page, degrading to a caption where it cannot render.

    `st.page_link` needs the multipage registry, which exists when the app is
    served normally but not when a single page is executed in isolation (as the
    test harness does). Falling back keeps both paths working.
    """
    try:
        st.page_link(target, label=label, icon=icon or None)
    except Exception:
        st.caption(f"{icon} {label}".strip())


def require_reviewer(reviewer: str) -> bool:
    if not reviewer.strip():
        st.warning("Enter your name in the sidebar before recording a decision. "
                   "An anonymous decision is not an accountable one.")
        return False
    return True


def session_get(key: str, default=None):
    return st.session_state.get(key, default)


def session_set(key: str, value) -> None:
    st.session_state[key] = value
