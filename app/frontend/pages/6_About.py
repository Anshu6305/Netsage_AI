"""About — architecture, provenance policy, limitations."""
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

page("About", "ℹ️")

import streamlit as st  # noqa: E402

from app import config  # noqa: E402
from app.frontend._ui import sidebar  # noqa: E402
from app.services import analytics_service, case_service  # noqa: E402

ctx = sidebar()

st.title("ℹ️ About NetSage AI")

st.markdown("""
NetSage AI is an AI-assisted troubleshooting helper for Cisco-style lab networks.
It reads a symptom, a topology note and `show` command output, and proposes a root
cause with an OSI layer, a confidence, the evidence it used, the next command to run
and fix steps — and then **stops**, and waits for a person.

It has no connectivity to any network device. It cannot execute configuration, and it
never claims to have.
""")

st.divider()
st.markdown("## Architecture")
st.code("""
Case input  (dataset case, or evidence you paste)
    |
    v  Evidence preparation        app/services/evidence_service.py
    |                              app/rules/parsers.py
    v  Deterministic rule checks   app/rules/checks.py  (mandatory six)
    |                              app/rules/protocol_checks.py  (extension set)
    |                              -> no AI involved at any point
    v  AI diagnosis                app/ai/providers.py   OpenAI | Anthropic | Mock
    |                              app/ai/prompt.py      prompts/diagnose_prompt.md
    v  Structured JSON             app/ai/schema.py      extract -> validate -> repair
    v  Evidence grounding          does the citation appear in YOUR capture?
    |
    v  HUMAN REVIEW  (required)    app/review/store.py   Accept | Edit | Reject
    v  Fix recommendation          RECOMMENDED != EXECUTED != VERIFIED
    v  Verification                what a person did, and what they observed
    v  Analytics                   app/services/analytics_service.py
""", language="text")

st.markdown(
    "The Streamlit pages contain no business logic. Everything they do goes through "
    "`app/services/`, which is why the whole application can be tested without a "
    "browser (`tests/test_services.py`).")

st.divider()
st.markdown("## Data provenance policy")
prov = analytics_service.provenance_metrics()
for tier in ("verified_packet_tracer", "reproducible_lab_scenario",
             "synthetic_evaluation"):
    n = prov["counts"].get(tier, 0)
    icon = case_service.PROVENANCE_ICON.get(tier, "⚪")
    st.markdown(f"#### {icon} `{tier}` — {n} case(s)")
    st.caption(case_service.PROVENANCE_BLURB.get(tier, ""))

st.info(
    "**No `.pkt` files exist in this project, and none can be generated.** Packet "
    "Tracer's save format is proprietary and can only be written by the application "
    "itself. Rather than fabricate them, every case carries a lab specification with "
    "the topology, the initial configuration, the exact fault to inject and the "
    "verification step — enough to rebuild it by hand in a few minutes.", icon="📁")

st.divider()
st.markdown("## Terminology")
st.markdown("""
| Term | What it actually measures |
| --- | --- |
| **AI first-pass agreement** | The AI's root cause matched the case's known-correct `expected_fault`, judged by an automated concept-key grader. Agreement with the **answer key** — not with a human, and not clinical accuracy. |
| **Human review outcome** | Accepted / Edited / Rejected recorded by a **named person**. |
| **Human correction rate** | (Edited + Rejected) / cases a human reviewed. |
| **Abstention rate** | How often the assistant said "insufficient evidence" instead of guessing. |
| **RECOMMENDED / EXECUTED / VERIFIED** | Three separate fix states. NetSage only ever sets the first. |

An earlier version of this project's dashboard called the first metric
"AI vs Human Agreement". That was the wrong name, and it has been corrected
throughout.
""")

st.divider()
st.markdown("## Review source tiers")
st.markdown("""
| Tier | What it is | Counts as human review? |
| --- | --- | --- |
| `human` | A named person recorded this decision themselves | **Yes** |
| `assistant-review` | An AI assistant analysed the diagnosis against the answer key and wrote up what it got right or wrong, staged for a person to confirm | No |
| `auto-triage` | The automated keyword grader proposed an outcome | No |

Only `human` entries appear in the human figures anywhere in this project.
""")

st.divider()
st.markdown("## Honest limitations")
st.markdown("""
- ⚠️ **One case out of 33 is a verified real capture.** The rest were authored; five of
  those are not reproducible in Packet Tracer at all and say so.
- ⚠️ **The default provider is a mock** — a deterministic keyword engine, not a language
  model. Everything it produces is labelled MOCK. Whether any live-model result exists
  in this repository is stated in the README and on the Analytics page.
- ⚠️ **The grader is keyword-based**, so it can mark a correct but differently-worded
  diagnosis as partial. That is exactly why the human review step exists.
- ⚠️ **The rule checker covers a fixed set of fault families.** `SKIPPED` is reported
  wherever the evidence needed was absent; zero findings is not a clean bill of health.
- ⚠️ **No authentication.** The app trusts the name typed into the reviewer box. It is a
  lab and coursework tool, not a production system of record.
- ⚠️ **Review storage is a local append-only file**, safe for one user at a time.
""")
st.caption("Full text: `docs/LIMITATIONS.md`. Compliance matrix: `COMPLIANCE.md`. "
           "Demo script: `DEMO_GUIDE.md`.")

st.divider()
c1, c2, c3 = st.columns(3)
c1.markdown(f"**Project root**  \n`{config.PROJECT_ROOT.name}/`")
c2.markdown(f"**Prompt**  \n`prompts/diagnose_prompt.md`")
c3.markdown(f"**Provider setting**  \n`NETSAGE_PROVIDER={config.PROVIDER}`")
