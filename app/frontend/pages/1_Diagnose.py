"""Diagnose — pick or create a case, run the rule checks and the AI."""
# Streamlit's `streamlit run` console script puts only the script's own folder on
# sys.path -- not the working directory -- so `import app...` fails unless the
# project root is added here. (`python -m streamlit` happens to add the cwd,
# which is why this only shows up with the plain `streamlit` command.)
import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[3]
if str(_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_ROOT))

from app.frontend._ui import (bootstrap, page)  # noqa: F401

page("Diagnose", "🔎")

import streamlit as st  # noqa: E402

from app.frontend._ui import (nav_link, provenance_badge, render_diagnosis, render_evidence_panel,
                              render_rule_findings, render_screenshots, sidebar)  # noqa: E402
from app.services import (case_service, diagnosis_service, evidence_service)  # noqa: E402

ctx = sidebar()

st.title("🔎 Diagnose")
st.caption("Evidence in, structured diagnosis out. The deterministic checks run first "
           "and always; the AI stage is optional and clearly labelled.")

mode = st.radio("Case source", ["Select an existing case", "Create a new case"],
                horizontal=True, key="case_mode")

# ------------------------------------------------------------------ input
if mode == "Select an existing case":
    cases = case_service.all_cases()
    if not cases:
        st.error("No cases loaded. Run `python3 data/build_cases.py`.")
        st.stop()

    fc1, fc2, fc3 = st.columns(3)
    category = fc1.selectbox("Category", ["All"] + case_service.categories())
    provenance = fc2.selectbox("Provenance", ["All"] + case_service.provenance_tiers(),
                               format_func=lambda p: case_service.PROVENANCE_LABEL.get(p, p))
    query = fc3.text_input("Search", placeholder="case id, symptom, concept…")

    filtered = case_service.filter_cases(category=category, provenance=provenance,
                                         query=query)
    if not filtered:
        st.warning("No case matches those filters.")
        st.stop()

    labels = [f"{c['case_id']} · {c['category']} · {c['concept_tag']}" for c in filtered]
    default_idx = next((i for i, c in enumerate(filtered)
                        if c["case_id"] == "PT-DHCP-001"), 0)
    picked = st.selectbox("Case", labels, index=default_idx, key="picked_case")
    case = case_service.get_case(picked.split(" · ")[0])
else:
    case = case_service.blank_case()
    n1, n2, n3 = st.columns(3)
    case["case_id"] = n1.text_input("Case ID", value="ADHOC-001")
    case["category"] = n2.selectbox("Category", case_service.categories() + ["Custom"],
                                    index=len(case_service.categories()))
    case["severity"] = n3.selectbox("Severity", ["Critical", "High", "Medium", "Low"],
                                    index=2)

st.divider()

left, right = st.columns([1, 1])

with left:
    st.markdown("### Case input")
    if mode == "Select an existing case":
        provenance_badge(case)
        m1, m2, m3 = st.columns(3)
        m1.metric("Category", case["category"])
        m2.metric("Severity", case["severity"])
        m3.metric("Difficulty", case.get("difficulty", "—"))
        st.text_area("Symptom", case["symptom"], height=90, disabled=True)
        st.text_area("Topology / lab note", case["topology_note"], height=100,
                     disabled=True)
        with st.expander("Show-command evidence", expanded=True):
            st.code(case["show_output"], language="text")
        render_screenshots(case)
        if case.get("baseline_output"):
            with st.expander("🟢 Healthy baseline capture (before the fault)"):
                st.caption("The same topology before the fault was injected. Diagnosing "
                           "this instead should produce no findings — that is what "
                           "proves the finding above is real.")
                st.code(case["baseline_output"], language="text")
    else:
        case["symptom"] = st.text_area(
            "Symptom", height=90,
            placeholder="What is the user actually reporting? e.g. 'PC cannot obtain an "
                        "IP address via DHCP; DHCP request fails.'")
        case["topology_note"] = st.text_area(
            "Topology / lab note", height=100,
            placeholder="Devices, interfaces, VLANs, addressing, what connects to what.")
        uploaded = st.file_uploader("Upload a `show` capture", type=["txt", "log", "cfg"])
        pasted = st.text_area("…or paste `show` command output", height=240,
                              placeholder="Router#show running-config | include dhcp\n…")
        case["show_output"] = (evidence_service.read_upload(uploaded) if uploaded
                               else evidence_service.normalise(pasted))
        if uploaded is not None:
            st.success(f"Loaded {uploaded.name} "
                       f"({len(case['show_output'].splitlines())} lines).")
        shot = st.file_uploader("Optional screenshot (context only — not parsed)",
                                type=["png", "jpg", "jpeg"])
        if shot is not None:
            st.image(shot, caption=shot.name)
            st.caption("Screenshots are shown to the reviewer for context. NetSage "
                       "diagnoses from the text evidence only — it does not read images.")
        if case["show_output"] and not evidence_service.looks_like_cisco_output(
                case["show_output"]):
            st.warning("This does not look like Cisco `show` output. The rule checker "
                       "will most likely report every check as SKIPPED.")

    b1, b2 = st.columns(2)
    run_rules = b1.button("▶ Run rule checks", use_container_width=True)
    run_ai = b2.button("🤖 Run AI diagnosis", type="primary", use_container_width=True)

# ------------------------------------------------------------------ run
if run_rules or run_ai:
    if not case.get("show_output", "").strip():
        st.error("No `show` output supplied. NetSage diagnoses from evidence — without "
                 "a capture there is nothing to reason about.")
    else:
        st.session_state.active_case = case
        rules = diagnosis_service.run_rule_checks(case)
        st.session_state.rule_result = rules
        if run_ai:
            try:
                with st.spinner(f"Running {ctx['provider']} diagnosis…"):
                    st.session_state.result = diagnosis_service.run_full_diagnosis(
                        case, ctx["provider"], ctx["model"])
                st.session_state.unsupported_params = (
                    st.session_state.result.provider_settings.get(
                        "unsupported_params", []))
            except diagnosis_service.DiagnosisUnavailable as exc:
                st.session_state.result = None
                st.session_state.ai_error = str(exc)
        else:
            st.session_state.result = None
            st.session_state.ai_error = ""

# ------------------------------------------------------------------ output
with right:
    st.markdown("### Results")
    rules = st.session_state.get("rule_result")
    result = st.session_state.get("result")
    ai_error = st.session_state.get("ai_error", "")

    if rules is None:
        st.info("Run the rule checks or a full diagnosis to see results here.")
    else:
        headline = diagnosis_service.headline(rules["findings"])
        if rules["failures"]:
            st.error(f"**Deterministic verdict:** {headline}")
        else:
            st.success(f"**Deterministic verdict:** {headline}")
        s = rules["summary"]
        k1, k2, k3 = st.columns(3)
        k1.metric("Violations", s["FAIL"])
        k2.metric("Checks passed", s["PASS"])
        k3.metric("Insufficient evidence", s["SKIPPED"])
        render_rule_findings(rules["findings"])

    if ai_error:
        st.warning(f"**Live AI diagnosis unavailable.** {ai_error}\n\nThe deterministic "
                   f"findings above still stand — they need no model, no API key and no "
                   f"network.", icon="🤖")

    if result is not None:
        st.markdown("### AI diagnosis")
        if not result.ok:
            st.error(f"**{result.error_type}** — {result.error}")
            st.caption("The AI stage failed. The rule findings above are unaffected: "
                       "they are computed independently and are what the reviewer "
                       "should work from.")
        else:
            render_diagnosis(result.diagnosis, case)
            nav_link("pages/2_Human_Review.py", "Review this diagnosis →", "👤")

st.divider()
active = st.session_state.get("active_case")
if active:
    render_evidence_panel(active.get("show_output", ""), active)
