#!/usr/bin/env python3
"""
End-to-end smoke test of the running application.

    python3 scripts/smoke_test.py

Drives the real Streamlit app through Streamlit's own AppTest harness and
checks the whole workflow, A through Q:

    A  application launches            J  Accept works
    B  Diagnose page works             K  Edit works
    C  an existing case loads          L  Reject works
    D  PT-DHCP-001 loads               M  the review persists
    E  evidence is displayed           N  Verification works
    F  the rule checker executes       O  Analytics works
    G  AI diagnosis runs (mock)        P  Case Library works
    H  the AI JSON validates           Q  no unhandled exceptions
    I  Human Review page works

This complements `pytest tests/` rather than replacing it: the test suite
asserts behaviour in isolation, this walks the user's actual path in order and
is what you run before recording a demo.

Reviews are written to a throwaway store, so running it never touches
`human_review/review_store.jsonl`.
"""
from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile

import _bootstrap  # noqa: F401
from app import config

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # pragma: no cover
    print("Streamlit is not installed. Run: pip install -r requirements.txt")
    raise SystemExit(2)

PAGES = config.PROJECT_ROOT / "app" / "frontend"
RESULTS: list[tuple[str, bool, str]] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((label, bool(ok), detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f"  - {detail}" if detail else ""))


def boot(script: pathlib.Path, **state):
    at = AppTest.from_file(str(script), default_timeout=120)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    return at


def text(at) -> str:
    out = []
    for coll in (at.markdown, at.info, at.success, at.warning, at.error, at.caption,
                 at.code):
        out += [str(m.value) for m in coll]
    return " ".join(out)


def sstate(at, key, default=None):
    try:
        return at.session_state[key]
    except (KeyError, AttributeError):
        return default


def main() -> int:
    from app.review.store import current_reviews

    print("NetSage AI - end-to-end smoke test")
    print("=" * 62)

    at = boot(PAGES / "streamlit_app.py")
    check("A. application launches", not at.exception, "Overview")

    at = boot(PAGES / "pages" / "1_Diagnose.py")
    check("B. Diagnose page works", not at.exception)
    picker = [s for s in at.selectbox if s.label == "Case"][0]
    check("C. an existing case loads", len(picker.options) >= config.MIN_CASES,
          f"{len(picker.options)} cases")
    check("D. PT-DHCP-001 loads", picker.value.startswith("PT-DHCP-001"))

    body = text(at)
    check("E. evidence is displayed",
          "no service dhcp" in body and "TESTPOOL" in body)

    [b for b in at.button if "Run rule checks" in b.label][0].click().run()
    check("F. the rule checker executes",
          "DHCP service appears to be globally disabled" in text(at)
          and not at.exception, "[critical] verdict")

    at2 = boot(PAGES / "pages" / "1_Diagnose.py")
    [b for b in at2.button if "Run AI diagnosis" in b.label][0].click().run()
    result = sstate(at2, "result")
    check("G. AI diagnosis runs", result is not None and result.ok,
          f"provider={getattr(result, 'provider', '?')}")
    d = result.diagnosis
    check("H. the AI JSON validates",
          all([d.case_id, d.root_cause, d.osi_layer, d.confidence, d.evidence,
               d.next_command, d.fix_steps]) and not d.warnings,
          f"layer={d.osi_layer} confidence={d.confidence} grounded={d.evidence_grounded}")

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="netsage-smoke-"))
    config.REVIEW_STORE_JSONL = tmp / "review_store.jsonl"
    config.REVIEW_LOG_CSV = tmp / "review_log.csv"
    store = config.REVIEW_STORE_JSONL

    def review(case_id, decision, corrected="", reason=""):
        a = boot(PAGES / "pages" / "1_Diagnose.py")
        sb = [s for s in a.selectbox if s.label == "Case"][0]
        sb.set_value([o for o in sb.options if o.startswith(case_id)][0]).run()
        [b for b in a.button if "Run AI diagnosis" in b.label][0].click().run()
        r = AppTest.from_file(str(PAGES / "pages" / "2_Human_Review.py"),
                              default_timeout=120)
        for key in ("result", "rule_result", "active_case"):
            r.session_state[key] = a.session_state[key]
        r.session_state["reviewer_name"] = "Smoke Test"
        r.run()
        [x for x in r.radio if x.label == "Decision"][0].set_value(decision)
        areas = {t.label: t for t in r.text_area}
        if corrected:
            areas["Corrected root cause (required for Edited)"].set_value(corrected)
        if reason:
            areas["Reason for the edit / rejection (required unless Accepted)"
                  ].set_value(reason)
        [b for b in r.button if "Record decision" in b.label][0].click().run()
        return r

    r = review("C001", "Accepted")
    check("I. Human Review page works", not r.exception)
    check("J. Accept works",
          current_reviews(store).get("C001", {}).get("review_status") == "Accepted")

    review("C006", "Edited", corrected="Gi0/0.10 is administratively shut down",
           reason="right fault, the interface needed naming explicitly")
    entry = current_reviews(store).get("C006", {})
    check("K. Edit works",
          entry.get("review_status") == "Edited"
          and entry.get("final_diagnosis", "").startswith("Gi0/0.10")
          and entry.get("ai_root_cause"),
          "the AI's original text is preserved alongside the correction")

    review("C022", "Rejected", reason="the ACL is applied inbound, not unapplied")
    entry = current_reviews(store).get("C022", {})
    check("L. Reject works", entry.get("review_status") == "Rejected"
          and entry.get("reviewer") == "Smoke Test")
    check("M. the review persists", store.exists() and len(current_reviews(store)) == 3,
          f"{len(current_reviews(store))} decisions on disk")

    v = boot(PAGES / "pages" / "3_Verification.py", reviewer_name="Smoke Test")
    check("N. Verification page works", not v.exception)
    [s for s in v.selectbox if s.label == "Case"][0].set_value("C001").run()
    [s for s in v.selectbox if s.label == "Fix state"][0].set_value("VERIFIED")
    [t for t in v.text_area if "What was done" in t.label][0].set_value(
        "Created VLAN 20 on SW1; show vlan brief lists it active with Fa0/5.")
    [b for b in v.button if "Record verification" in b.label][0].click().run()
    check("N2. verification is recorded",
          current_reviews(store).get("C001", {}).get("fix_state") == "VERIFIED")

    a = boot(PAGES / "pages" / "4_Analytics.py")
    check("O. Analytics page works", not a.exception,
          f"{len(list(a.metric))} metrics rendered")
    check("O2. terminology is correct",
          "AI first-pass agreement" in text(a) and "AI vs Human Agreement" not in text(a))

    lib = boot(PAGES / "pages" / "5_Case_Library.py")
    check("P. Case Library works", not lib.exception)
    [s for s in lib.selectbox if s.label == "Case"][0].set_value("PT-DHCP-001").run()
    check("P2. the library shows the real case",
          not lib.exception and "PT-DHCP-001" in text(lib))

    about = boot(PAGES / "pages" / "6_About.py")
    check("Q. About page works", not about.exception)

    shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print("=" * 62)
    print(f"{passed}/{len(RESULTS)} checks passed")
    if passed != len(RESULTS):
        print("\nFAILED:")
        for label, ok, detail in RESULTS:
            if not ok:
                print(f"  - {label} {detail}")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
