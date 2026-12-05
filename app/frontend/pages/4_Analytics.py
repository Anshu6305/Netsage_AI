"""Analytics — dataset, AI performance, human review, rules, provenance."""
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

page("Analytics", "📊")

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.frontend._ui import sidebar  # noqa: E402
from app.services import analytics_service, case_service  # noqa: E402

ctx = sidebar()

st.title("📊 Analytics")
st.caption("Every figure is computed from the recorded run, the rule findings and the "
           "review store. Nothing on this page is hardcoded.")

data = analytics_service.overview()
ds, prov, rev, rules, ev = (data["dataset"], data["provenance"], data["review"],
                            data["rules"], data["evaluation"])

# --------------------------------------------------------------- provenance
if ev.get("available"):
    p = ev["provenance"]
    if p["is_mock"]:
        st.warning(
            f"**MOCK / TEST EVALUATION.** These AI figures come from the offline "
            f"deterministic heuristic engine (`{p['model']}`), not a language model. "
            f"They measure the pipeline and a rule/keyword baseline. Do not quote them "
            f"as AI accuracy.", icon="⚠️")
    else:
        st.info(f"**LIVE LLM EVALUATION** — `{p['provider']}:{p['model']}`, run "
                f"{p['run_timestamp']}.", icon="🤖")
else:
    st.info("No diagnosis run recorded yet. Run `python3 scripts/run_diagnosis.py`.")

# ------------------------------------------------------------------ dataset
st.markdown("### Dataset")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total cases", ds["total"])
c2.metric("Fault categories", ds["categories_covered"])
c3.metric("Verified real captures", ds["verified_real_cases"])
c4.metric("Reproducible or verified",
          prov["counts"].get("verified_packet_tracer", 0)
          + prov["counts"].get("reproducible_lab_scenario", 0))

d1, d2, d3 = st.columns(3)
with d1:
    st.markdown("**Cases by category**")
    st.bar_chart(pd.Series(ds["by_category"]).sort_values(ascending=False))
with d2:
    st.markdown("**Cases by severity**")
    order = ["Critical", "High", "Medium", "Low"]
    sev = {k: ds["by_severity"].get(k, 0) for k in order if k in ds["by_severity"]}
    st.bar_chart(pd.Series(sev))
with d3:
    st.markdown("**Cases by provenance**")
    st.bar_chart(pd.Series({case_service.PROVENANCE_LABEL.get(k, k): v
                            for k, v in prov["counts"].items()}))
st.caption("Provenance tiers: a case is only *verified* when a real captured session "
           "with screenshots backs it. See **About** for the policy.")

# ----------------------------------------------------------- AI performance
st.divider()
st.markdown("### AI first-pass agreement")
st.caption("How often the AI's root cause matched the case's known-correct "
           "`expected_fault`, judged by the automated concept-key grader. This is "
           "agreement with the **answer key** — not with a human, and not clinical "
           "accuracy.")

if ev.get("available"):
    t, r = ev["totals"], ev["rates"]
    a1, a2, a3, a4, a5 = st.columns(5)
    a1.metric("Cases evaluated", t["total_cases"])
    a2.metric("Correct first pass", t["correct_first_pass"])
    a3.metric("First-pass agreement", f"{r['first_pass_agreement']:.0%}")
    a4.metric("Incorrect", t["incorrect"])
    a5.metric("Abstained", t["abstained_insufficient_evidence"],
              help="Declared insufficient evidence instead of guessing. Reported "
                   "separately — honest, but it does not resolve the case.")

    b1, b2 = st.columns(2)
    with b1:
        st.markdown("**Agreement by category**")
        st.dataframe(pd.DataFrame(ev["by_category"]).T.fillna(0).astype(int))
    with b2:
        st.markdown("**Agreement by severity**")
        st.dataframe(pd.DataFrame(ev["by_severity"]).T.fillna(0).astype(int))

    conf = data["confidence"]
    if conf.get("available"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Confidence distribution**")
            st.bar_chart(pd.Series(conf["distribution"]))
        with c2:
            st.markdown("**Evidence grounding**")
            st.bar_chart(pd.Series(conf["grounding"]))
            st.caption("Does the diagnosis's cited evidence actually appear in the "
                       "supplied capture?")
else:
    st.info("Run a diagnosis to populate this section.")

# ------------------------------------------------------------ human review
st.divider()
st.markdown("### Human review outcome")
st.caption("Only decisions recorded by a **named person** count here. Staged AI-assistant "
           "analyses and automated triage are shown separately and never mixed in.")

h = rev["human"]
r1, r2, r3, r4, r5 = st.columns(5)
r1.metric("Reviewed by a human", rev["reviewed_by_human"])
r2.metric("Accepted", h["accepted"])
r3.metric("Edited", h["edited"])
r4.metric("Rejected", h["rejected"])
r5.metric("Human correction rate",
          f"{h['correction_rate']:.0%}" if h["correction_rate"] is not None else "n/a",
          help="(Edited + Rejected) / cases a human reviewed.")

if rev["reviewed_by_human"] == 0:
    st.warning(
        f"**No case has been reviewed by a named human yet.** {rev['awaiting_human']} "
        f"carry staged proposals ({rev['staged']['accepted']} Accepted / "
        f"{rev['staged']['edited']} Edited / {rev['staged']['rejected']} Rejected) from "
        f"{', '.join(f'{v} {k}' for k, v in rev['staged']['by_source'].items())}. "
        f"Those are proposals, not decisions.", icon="⏳")
else:
    st.bar_chart(pd.Series({"Accepted": h["accepted"], "Edited": h["edited"],
                            "Rejected": h["rejected"]}))

st.markdown("**Fix lifecycle**")
st.caption("NetSage only ever sets RECOMMENDED. The rest record what a person did on a "
           "device.")
st.bar_chart(pd.Series(rev["fix_state"]))

# ------------------------------------------------------------ rule checker
st.divider()
st.markdown("### Deterministic rule checker")
if rules.get("available"):
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Violations found", rules["failures"])
    q2.metric("Cases with findings", rules["cases_with_findings"])
    q3.metric("Checks implemented", len(rules["all_checks"]),
              f"{len(rules['mandatory_checks'])} mandatory")
    q4.metric("Control false positives", rules["control_false_positives"],
              help="A healthy control case must produce zero findings.")
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Violations by check**")
        st.bar_chart(pd.Series(rules["by_check"]).sort_values(ascending=False))
    with g2:
        st.markdown("**Violations by severity**")
        st.bar_chart(pd.Series(rules["by_severity"]))
    st.caption(f"Mandatory six: {', '.join(f'`{c}`' for c in rules['mandatory_checks'])}. "
               f"Extension set: "
               f"{', '.join(f'`{c}`' for c in rules['all_checks'][6:])}.")
else:
    st.info("No rule-checker findings recorded. Run "
            "`python3 scripts/run_rule_checker.py`.")

# --------------------------------------------------------------- full table
st.divider()
st.markdown("### Per-case detail")
st.caption("This is exactly the table the Excel workbook's Raw Data sheet is built "
           "from — the spreadsheet and this page are the same numbers.")
st.dataframe(pd.DataFrame(analytics_service.per_case_table()), hide_index=True)

st.caption("Spreadsheet: `dashboard/NetSage_AI_Dashboard.xlsx` "
           "(rebuild with `python3 scripts/build_dashboard.py`). "
           "Full report: `data/evaluation/evaluation_report.md`.")
