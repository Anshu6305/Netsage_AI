"""Case Library — browse the dataset, its evidence and its lab specifications."""
# Streamlit's `streamlit run` console script puts only the script's own folder on
# sys.path -- not the working directory -- so `import app...` fails unless the
# project root is added here. (`python -m streamlit` happens to add the cwd,
# which is why this only shows up with the plain `streamlit` command.)
import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[3]
if str(_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_ROOT))

from app.frontend._ui import bootstrap, page  # noqa: F401

page("Case Library", "📚")

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app import config  # noqa: E402
from app.frontend._ui import (nav_link, provenance_badge,
                              render_screenshots, sidebar)  # noqa: E402
from app.services import case_service, review_service  # noqa: E402

ctx = sidebar()

st.title("📚 Case library")
st.caption("Every case, its evidence, its provenance and the lab specification that "
           "lets you rebuild it.")

cases = case_service.all_cases()
if not cases:
    st.error("No cases loaded. Run `python3 data/build_cases.py`.")
    st.stop()

f1, f2, f3, f4 = st.columns(4)
category = f1.selectbox("Category", ["All"] + case_service.categories())
severity = f2.selectbox("Severity", ["All"] + case_service.severities())
provenance = f3.selectbox("Provenance", ["All"] + case_service.provenance_tiers(),
                          format_func=lambda p: case_service.PROVENANCE_LABEL.get(p, p))
query = f4.text_input("Search", placeholder="case id, symptom, concept…")

rows = case_service.filter_cases(category, severity, provenance, query)
reviews = review_service.all_current()

st.markdown(f"**{len(rows)}** of {len(cases)} cases")

table = []
for c in rows:
    r = reviews.get(c["case_id"], {})
    table.append({
        "": case_service.PROVENANCE_ICON.get(c.get("provenance", ""), "⚪"),
        "case_id": c["case_id"],
        "category": c["category"],
        "severity": c["severity"],
        "difficulty": c.get("difficulty", ""),
        "osi_layer": c["osi_layer"],
        "concept": c["concept_tag"],
        "provenance": c.get("provenance", ""),
        "review": r.get("review_status", "—"),
        "reviewed_by": ("human" if r.get("review_source") == "human"
                        else r.get("review_source", "—")),
    })
st.dataframe(pd.DataFrame(table), hide_index=True)

st.divider()
st.markdown("### Case detail")
cid = st.selectbox("Case", [c["case_id"] for c in rows], key="library_case")
case = case_service.get_case(cid)

provenance_badge(case)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Category", case["category"])
m2.metric("Severity", case["severity"])
m3.metric("OSI layer", case["osi_layer"])
m4.metric("Difficulty", case.get("difficulty", "—"))

st.markdown(f"**Concept.** {case['concept_tag']}")
st.markdown(f"**Symptom.** {case['symptom']}")
st.markdown(f"**Topology.** {case['topology_note']}")

t_ev, t_ans, t_lab = st.tabs(["Evidence", "Expected answer", "Lab specification"])

with t_ev:
    st.code(case["show_output"], language="text")
    if case.get("baseline_output"):
        st.markdown("**Healthy baseline (before the fault)**")
        st.code(case["baseline_output"], language="text")
    if case.get("supporting_output"):
        st.markdown("**Supporting evidence**")
        st.code(case["supporting_output"], language="text")
    render_screenshots(case)
    st.caption(f"Standalone evidence file: "
               f"`data/show_outputs/{case['case_id']}.txt`")

with t_ans:
    st.markdown("**Expected fault**")
    st.info(case["expected_fault"])
    st.markdown("**Next diagnostic command**")
    st.code(case["next_command"], language="text")
    st.markdown("**Recommended fix**")
    st.caption("A recommendation. NetSage AI never applies configuration.")
    st.write(case["expected_fix"])
    st.markdown("**Verification**")
    st.code(case["verification_command"], language="text")
    st.success(case["expected_verification"])

with t_lab:
    st.caption(case.get("reproduction_note", ""))
    spec = case_service.lab_spec_path(case)
    if spec:
        st.markdown(spec.read_text(encoding="utf-8"))
        st.caption(f"Source: `data/reproducible_labs/{case['case_id']}/`")
    else:
        st.info("No lab specification generated yet. Run "
                "`python3 scripts/build_lab_specs.py`.")
    folder = case_service.real_case_folder(case)
    if folder:
        st.success(f"📸 Original session material: `{case['lab_folder']}` — "
                   f"screenshots, the original lab instructions and the transcribed "
                   f"captures.")

st.divider()
nav_link("pages/1_Diagnose.py", f"Diagnose {cid} →", "🔎")
