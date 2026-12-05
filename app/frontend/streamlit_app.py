"""
NetSage AI — entry point (Overview).

    streamlit run app/frontend/streamlit_app.py

The pages in `pages/` carry the workflow: Diagnose, Human Review,
Verification, Analytics, Case Library, About. All business logic lives in
`app/services/`; these files only describe screens.
"""
# Streamlit's `streamlit run` console script puts only the script's own folder on
# sys.path -- not the working directory -- so `import app...` fails unless the
# project root is added here. (`python -m streamlit` happens to add the cwd,
# which is why this only shows up with the plain `streamlit` command.)
import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[2]
if str(_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_ROOT))

from app.frontend._ui import bootstrap, nav_link, page, sidebar  # noqa: F401

page("Overview", "🛰️")

import streamlit as st  # noqa: E402

from app.services import analytics_service, case_service, review_service  # noqa: E402

ctx = sidebar()

st.title("🛰️ NetSage AI")
st.markdown("#### AI-assisted Cisco network troubleshooting, with mandatory human review")

st.markdown(
    "Give NetSage a symptom, a topology note and Cisco `show` output. It runs "
    "deterministic checks over the evidence, asks an AI model for a diagnosis, "
    "validates the answer against the evidence you supplied — and then **stops**, "
    "and waits for a person to accept, edit or reject it. "
    "It never connects to a device and never applies configuration.")

summary = case_service.dataset_summary()
counts = review_service.counts()
rules = analytics_service.rule_checker_metrics()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Cases", summary["total"], f"{summary['categories_covered']} fault categories")
c2.metric("Verified real captures", summary["verified_real_cases"],
          "Packet Tracer session")
c3.metric("Reviewed by a human", counts["human"],
          f"{counts['awaiting']} awaiting" if counts["awaiting"] else "all reviewed",
          delta_color="off")
c4.metric("Rule violations",
          rules.get("failures", 0) if rules.get("available") else "—",
          f"{len(rules.get('all_checks', []))} checks" if rules.get("available") else "")

st.divider()

left, right = st.columns([3, 2])

with left:
    st.markdown("### Start here")
    st.markdown(
        "**1 · Diagnose** — pick a case (or paste your own evidence) and run the rule "
        "checks and the AI diagnosis.  \n"
        "**2 · Human Review** — accept, edit or reject the diagnosis under your own "
        "name, with a recorded reason.  \n"
        "**3 · Verification** — record what was actually done on the device and whether "
        "it worked.  \n"
        "**4 · Analytics** — agreement, review outcomes, provenance, rule findings.  \n"
        "**5 · Case Library** — browse the dataset and its lab specifications.  \n"
        "**6 · About** — architecture, provenance policy and honest limitations.")

    st.markdown("### The real Packet Tracer case")
    try:
        real = case_service.get_case("PT-DHCP-001")
        st.success(
            f"**`PT-DHCP-001` — {real['concept_tag']}.** Built and broken in a real "
            f"Packet Tracer session, with {real.get('screenshot_count', 0)} screenshots "
            f"of the capture. It is the recommended demo case: the deterministic "
            f"checker identifies the fault from the literal `no service dhcp` line, "
            f"with no AI involved.", icon="📸")
        nav_link("pages/1_Diagnose.py", "Open PT-DHCP-001 in Diagnose →", "🔎")
    except case_service.CaseNotFound:
        st.warning("PT-DHCP-001 is not in the dataset. Run "
                   "`python3 data/build_cases.py`.")

with right:
    st.markdown("### Dataset provenance")
    prov = analytics_service.provenance_metrics()
    for tier, n in prov["counts"].items():
        icon = case_service.PROVENANCE_ICON.get(tier, "⚪")
        st.markdown(f"{icon} **{n}** · {prov['labels'].get(tier, tier)}")
    st.caption(
        "Only cases with a real captured session are marked verified. The rest say "
        "plainly that they were authored. See **About** for the full policy.")

    st.markdown("### Review status")
    if counts["human"] == 0:
        st.warning(
            f"**No case has been reviewed by a named human yet.** "
            f"{counts['awaiting']} carry staged proposals — an AI assistant's analysis "
            f"or automated triage — which are reported separately and never counted as "
            f"human review.", icon="⏳")
    else:
        st.markdown(f"✅ **{counts['human']}** reviewed by a person  \n"
                    f"⏳ **{counts['awaiting']}** awaiting confirmation")
    nav_link("pages/2_Human_Review.py", "Open the review queue →", "👤")

st.divider()
st.caption(
    "NetSage AI is an assistant, not an autonomous network administrator. Every fix it "
    "produces is a recommendation; `RECOMMENDED`, `EXECUTED` and `VERIFIED` are tracked "
    "as three different states and only the first is ever set by this system.")
