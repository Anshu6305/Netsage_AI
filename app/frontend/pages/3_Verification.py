"""Verification — the fix lifecycle: RECOMMENDED → EXECUTED → VERIFIED."""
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

page("Verification", "✅")

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.frontend._ui import require_reviewer, sidebar  # noqa: E402
from app.services import case_service, review_service  # noqa: E402

ctx = sidebar()

st.title("✅ Fix and verification")

st.error(
    "**NetSage AI never applies configuration.** It produces a *recommendation*. "
    "A human runs the commands on the device and records what actually happened here. "
    "The three states below are deliberately separate so this system can never claim "
    "credit for a fix it only suggested.", icon="⚠️")

s1, s2, s3 = st.columns(3)
s1.info("**RECOMMENDED**  \nNetSage proposed a fix. This is the only state NetSage "
        "itself can set.")
s2.warning("**EXECUTED**  \nA person applied the configuration on the device. Not yet "
           "proven to work.")
s3.success("**VERIFIED**  \nA person ran the verification command and saw the expected "
           "result.")

st.divider()

reviews = review_service.all_current()
if not reviews:
    st.info("No case has a review decision yet. Verification follows review — record a "
            "decision on the **Human Review** page first.")
    st.stop()

cases = {c["case_id"]: c for c in case_service.all_cases()}
reviewed_ids = sorted(reviews)

default_idx = 0
active = st.session_state.get("active_case")
if active and active.get("case_id") in reviewed_ids:
    default_idx = reviewed_ids.index(active["case_id"])

cid = st.selectbox("Case", reviewed_ids, index=default_idx, key="verify_case")
review = reviews[cid]
case = cases.get(cid, {})

st.markdown(f"### `{cid}` — {case.get('concept_tag', '')}")
st.caption(f"Review outcome: **{review.get('review_status')}** by "
           f"*{review.get('reviewer')}* ({review.get('review_source')})")

col_l, col_r = st.columns([1, 1])

with col_l:
    st.markdown("#### 1 · Recommended fix")
    st.caption("Status: **RECOMMENDED** — not executed by this system.")
    final = review.get("final_diagnosis") or review.get("ai_root_cause", "")
    if final:
        st.markdown("**Final diagnosis of record**")
        st.info(final)
    if case.get("expected_fix"):
        st.markdown("**Fix**")
        st.code(case["expected_fix"], language="text")

    st.markdown("#### 2 · Verification command")
    vcmd = case.get("verification_command") or review.get("verification_command", "")
    st.code(vcmd or "(none recorded)", language="text")
    if case.get("expected_verification"):
        st.markdown("**A successful fix looks like**")
        st.success(case["expected_verification"])

with col_r:
    st.markdown("#### 3 · Record what you actually did")
    current_state = review.get("fix_state", "RECOMMENDED")
    st.caption(f"Current state: **{current_state}** — "
               f"{review_service.FIX_STATE_LABEL.get(current_state, '')}")

    with st.form("verify_form"):
        state = st.selectbox(
            "Fix state", list(review_service.VALID_FIX_STATE),
            index=list(review_service.VALID_FIX_STATE).index(current_state),
            format_func=lambda s: f"{s} — {review_service.FIX_STATE_LABEL[s]}")
        observed = st.text_area(
            "What was done, and what did you observe?", height=140,
            value=review.get("final_resolution", ""),
            placeholder="e.g. Ran `service dhcp` on Router0. `show running-config | "
                        "include service dhcp` no longer shows `no service dhcp`. PC0 "
                        "leased 192.168.10.2 and reports 'DHCP request successful.'")
        submitted = st.form_submit_button("💾 Record verification", type="primary")

    if submitted:
        needs_name = state in ("EXECUTED", "VERIFIED", "FAILED")
        if needs_name and not require_reviewer(ctx["reviewer"]):
            pass
        else:
            try:
                review_service.record_verification(
                    case_id=cid, fix_state=state, observed=observed,
                    reviewer=ctx["reviewer"], verification_command=vcmd)
                review_service.export()
                st.success(f"Recorded **{state}** for `{cid}`.")
            except review_service.ReviewError as exc:
                st.error(str(exc))

    if case_service.is_real(case):
        st.markdown("---")
        st.caption("📸 This is the verified Packet Tracer case. Apply the fix in Packet "
                   "Tracer, re-run the verification command, and screenshot the result "
                   "for your demo.")

st.divider()
st.markdown("### Fix lifecycle across all reviewed cases")
counts = review_service.counts()["fix_state"]
cols = st.columns(len(counts))
for col, (state, n) in zip(cols, counts.items()):
    col.metric(state, n)

rows = []
for case_id, r in sorted(reviews.items()):
    rows.append({
        "case_id": case_id,
        "review": r.get("review_status", ""),
        "fix_state": r.get("fix_state", ""),
        "verification_status": r.get("verification_status", ""),
        "reviewer": r.get("reviewer", ""),
    })
st.dataframe(pd.DataFrame(rows), hide_index=True)
st.caption("Everything reads `RECOMMENDED` until a person records otherwise. That is "
           "the correct and honest default.")
