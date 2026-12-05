"""Human Review — Accept / Edit / Reject, and the confirmation queue."""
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

page("Human Review", "👤")

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.frontend._ui import (DECISION_ICON, nav_link,
                              render_rule_findings, require_reviewer, sidebar)  # noqa: E402
from app.services import case_service, review_service  # noqa: E402

ctx = sidebar()

st.title("👤 Human review")
st.caption("A diagnosis is a recommendation until a named person decides on it. "
           "Nothing here overwrites what the AI said — the original and the correction "
           "are stored side by side.")

tab_current, tab_queue, tab_log = st.tabs(
    ["Review the current diagnosis", "Review queue", "Decision log"])

# ------------------------------------------------------- current diagnosis
with tab_current:
    result = st.session_state.get("result")
    rules = st.session_state.get("rule_result")
    case = st.session_state.get("active_case")

    if result is None or not getattr(result, "ok", False):
        st.info("No diagnosis in this session yet. Run one on the **Diagnose** page, "
                "then come back — or use the **Review queue** tab to work through the "
                "staged cases.")
    else:
        d = result.diagnosis
        st.markdown(f"### Case `{result.case_id}`")
        if case:
            st.caption(f"{case.get('category','')} · {case.get('severity','')} · "
                       f"{case.get('concept_tag','')}")
            with st.expander("Symptom and evidence", expanded=False):
                st.markdown(f"**Symptom.** {case.get('symptom','')}")
                st.markdown(f"**Topology.** {case.get('topology_note','')}")
                st.code(case.get("show_output", ""), language="text")
        if rules:
            render_rule_findings(rules["findings"], expanded=False)

        st.markdown("#### What the AI proposed")
        if d.is_mock:
            st.warning("MOCK / TEST MODE — offline heuristic engine, not a language "
                       "model.", icon="⚠️")
        st.info(d.root_cause)
        c1, c2, c3 = st.columns(3)
        c1.metric("OSI layer", d.osi_layer)
        c2.metric("Confidence", d.confidence.upper())
        c3.metric("Evidence grounded",
                  "Yes" if d.evidence_grounded else
                  "No" if d.evidence_grounded is False else "n/a")
        if d.evidence_grounded is False:
            st.error("The evidence-grounding check failed on this diagnosis. Read the "
                     "citation against the capture before accepting it.")

        if case and case.get("expected_fault"):
            with st.expander("Compare against the dataset's known-correct answer"):
                st.markdown(f"**Expected fault.** {case['expected_fault']}")
                hint = review_service.triage_hint(d.root_cause, case["expected_fault"])
                st.caption(f"Automated triage verdict: **{hint['verdict']}** — proposes "
                           f"*{hint['proposed_status']}*. {hint['reason']}")
                st.caption("This is a keyword comparison, not your decision. It is "
                           "stored separately and never counted as human review.")

        st.markdown("#### Your decision")
        with st.form("review_form"):
            decision = st.radio(
                "Decision", list(review_service.VALID_STATUS), horizontal=True,
                help="Accepted: correct as written. Edited: right direction, wrong "
                     "detail. Rejected: wrong — following it would mislead.")
            cc1, cc2 = st.columns(2)
            corrected = cc1.text_area(
                "Corrected root cause (required for Edited)", height=110,
                placeholder="What the root cause actually is.")
            corrected_layer = cc2.selectbox(
                "Corrected OSI layer (optional)",
                ["(unchanged)", "Layer 1", "Layer 1/2", "Layer 2", "Layer 3",
                 "Layer 3/4", "Layer 4", "Layer 7"])
            reason = st.text_area(
                "Reason for the edit / rejection (required unless Accepted)", height=100,
                placeholder="What did the AI get wrong, and how would it have misled an "
                            "engineer?")
            notes = st.text_area("Reviewer notes (optional)", height=70)
            submitted = st.form_submit_button("💾 Record decision", type="primary")

        if submitted:
            if require_reviewer(ctx["reviewer"]):
                try:
                    entry = review_service.record(
                        case=case or {"case_id": result.case_id},
                        diagnosis=d, decision=decision, reviewer=ctx["reviewer"],
                        corrected_root_cause=corrected,
                        corrected_osi_layer=("" if corrected_layer == "(unchanged)"
                                             else corrected_layer),
                        correction_reason=reason, notes=notes)
                    review_service.export()
                    st.success(f"{DECISION_ICON.get(decision,'')} Recorded **{decision}** "
                               f"for `{result.case_id}` by {entry['reviewer']}. "
                               f"Exported to `human_review/review_log.csv`.")
                    nav_link("pages/3_Verification.py", "Record the fix and verification →", "✅")
                except review_service.ReviewError as exc:
                    st.error(str(exc))

# ------------------------------------------------------------- review queue
with tab_queue:
    st.markdown("### Cases awaiting a human decision")
    st.caption("Each row carries a staged proposal — an AI assistant's written analysis, "
               "or automated keyword triage. Neither counts as human review. Read one, "
               "then confirm it as your own decision or open it in Diagnose to work "
               "through it properly.")

    rows = review_service.queue(case_service.all_cases())
    if not rows:
        st.success("Every case has been reviewed by a named person. Nothing is pending.")
    else:
        st.info(f"**{len(rows)}** case(s) awaiting confirmation. Cases the AI got wrong "
                f"are listed first — that is where oversight matters most.")
        df = pd.DataFrame(rows)
        st.dataframe(
            df[["case_id", "category", "severity", "staged_status", "staged_source"]],
            hide_index=True)

        st.markdown("#### Confirm a staged decision")
        choice = st.selectbox("Case", [r["case_id"] for r in rows], key="queue_case")
        row = next(r for r in rows if r["case_id"] == choice)

        st.markdown(f"**Staged outcome:** {DECISION_ICON.get(row['staged_status'],'')} "
                    f"`{row['staged_status']}` "
                    f"— *{review_service.SOURCE_LABEL.get(row['staged_source'], '')}*")
        st.markdown("**What the AI said**")
        st.info(row["ai_root_cause"] or "(none recorded)")
        if row["staged_status"] != "Accepted":
            st.markdown("**Correct diagnosis**")
            st.success(row["corrected_root_cause"] or row["expected_fault"])
        st.markdown("**Staged analysis**")
        st.write(row["staged_reason"] or row["staged_notes"] or "(none)")

        with st.form("confirm_form"):
            note = st.text_area("Anything to add in your own words (optional)",
                                height=80)
            agree = st.checkbox("I have read this analysis and I adopt it as my own "
                                "review decision.")
            confirm = st.form_submit_button("✅ Confirm as my decision", type="primary")
        if confirm:
            if not agree:
                st.error("Tick the box to confirm you have actually read the analysis.")
            elif require_reviewer(ctx["reviewer"]):
                try:
                    review_service.confirm_as_human(choice, ctx["reviewer"], note)
                    review_service.export()
                    st.success(f"`{choice}` is now recorded as your review decision. "
                               f"Reload to refresh the queue.")
                except review_service.ReviewError as exc:
                    st.error(str(exc))

# -------------------------------------------------------------- decision log
with tab_log:
    st.markdown("### Every decision recorded")
    st.caption("Append-only. Changing your mind about a case writes a new entry; the "
               "earlier one survives.")
    current = review_service.all_current()
    if not current:
        st.info("No decisions recorded yet.")
    else:
        df = pd.DataFrame(current.values())
        cols = [c for c in ["case_id", "review_status", "reviewer", "review_source",
                            "review_date", "ai_confidence", "fix_state",
                            "verification_status"] if c in df.columns]
        st.dataframe(df[cols].sort_values("case_id"), hide_index=True)

        st.markdown("#### Full history for one case")
        cid = st.selectbox("Case", sorted(current), key="hist_case")
        hist = review_service.history_for(cid)
        st.caption(f"{len(hist)} entr{'y' if len(hist) == 1 else 'ies'} for `{cid}`")
        for h in hist:
            st.markdown(
                f"- `{h.get('review_date','')}` — "
                f"{DECISION_ICON.get(h.get('review_status'),'')} "
                f"**{h.get('review_status')}** by *{h.get('reviewer')}* "
                f"({h.get('review_source')})")
            if h.get("correction_reason"):
                st.caption(f"    ↳ {h['correction_reason']}")
