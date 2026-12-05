"""
Frontend smoke tests, driven through Streamlit's own AppTest harness.

Each page is a separate script, so each is tested as one. These drive the real
app: they select a case, run the checks and the AI, record a review, confirm a
staged entry and record a verification, then assert the store actually changed.

COLLECTION NOTE
---------------
These tests need Streamlit installed. They are guarded with `skipif` rather
than `importorskip` deliberately: `importorskip` at module level stops the
tests being *collected* at all, so the suite would report 237 tests on a
machine without Streamlit and 276 on one with it. A suite whose size depends
on the environment makes the documented count meaningless. With `skipif` the
39 tests are always collected and reported as skipped when Streamlit is
absent, so `pytest tests/` collects 276 everywhere.

Install everything with `pip install -r requirements.txt`; Streamlit is a
required dependency of this project, not an optional one.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

from app import config

STREAMLIT_AVAILABLE = importlib.util.find_spec("streamlit") is not None

pytestmark = pytest.mark.skipif(
    not STREAMLIT_AVAILABLE,
    reason="streamlit is not installed - run `pip install -r requirements.txt`")

if STREAMLIT_AVAILABLE:  # pragma: no branch
    from streamlit.testing.v1 import AppTest
else:  # the module must still import cleanly so its tests can be collected
    AppTest = None

FRONTEND = config.PROJECT_ROOT / "app" / "frontend"
HOME = str(FRONTEND / "streamlit_app.py")
DIAGNOSE = str(FRONTEND / "pages" / "1_Diagnose.py")
REVIEW = str(FRONTEND / "pages" / "2_Human_Review.py")
VERIFY = str(FRONTEND / "pages" / "3_Verification.py")
ANALYTICS = str(FRONTEND / "pages" / "4_Analytics.py")
LIBRARY = str(FRONTEND / "pages" / "5_Case_Library.py")
ABOUT = str(FRONTEND / "pages" / "6_About.py")

ALL_PAGES = [HOME, DIAGNOSE, REVIEW, VERIFY, ANALYTICS, LIBRARY, ABOUT]


@pytest.fixture
def isolated_store(tmp_path, monkeypatch):
    """Run against a throwaway copy of the review store."""
    store = tmp_path / "review_store.jsonl"
    if config.REVIEW_STORE_JSONL.exists():
        shutil.copy(config.REVIEW_STORE_JSONL, store)
    monkeypatch.setattr(config, "REVIEW_STORE_JSONL", store)
    monkeypatch.setattr(config, "REVIEW_LOG_CSV", tmp_path / "review_log.csv")
    return store


def _boot(script):
    at = AppTest.from_file(script, default_timeout=120)
    at.run()
    assert not at.exception, at.exception
    return at


def _text(at):
    parts = [m.value for m in at.markdown]
    parts += [m.value for m in at.info] + [m.value for m in at.success]
    parts += [m.value for m in at.warning] + [m.value for m in at.error]
    parts += [m.value for m in at.caption]
    return " ".join(str(p) for p in parts)


def _select_case(at, case_id, key="picked_case"):
    sb = [s for s in at.selectbox if s.label == "Case"][0]
    sb.set_value([o for o in sb.options if o.startswith(case_id)][0]).run()
    return at


def _run_diagnosis(at, ai=True):
    label = "Run AI diagnosis" if ai else "Run rule checks"
    [b for b in at.button if label in b.label][0].click().run()
    assert not at.exception, at.exception
    return at


# ------------------------------------------------------------- every page
@pytest.mark.parametrize("script", ALL_PAGES)
def test_every_page_loads_without_error(script):
    at = _boot(script)
    assert at.title or at.markdown


def test_home_reports_the_real_case():
    body = _text(_boot(HOME))
    assert "PT-DHCP-001" in body
    assert "Packet Tracer" in body


def test_home_shows_provenance_breakdown():
    body = _text(_boot(HOME))
    assert "Verified Packet Tracer capture" in body


# ------------------------------------------------------------ diagnose page
def test_diagnose_defaults_to_the_real_case():
    at = _boot(DIAGNOSE)
    sb = [s for s in at.selectbox if s.label == "Case"][0]
    assert sb.value.startswith("PT-DHCP-001")


def test_rule_checks_run_without_the_ai():
    at = _run_diagnosis(_boot(DIAGNOSE), ai=False)
    body = _text(at)
    assert "Deterministic verdict" in body
    assert "DHCP service appears to be globally disabled" in body


def test_real_case_diagnosis_end_to_end():
    at = _run_diagnosis(_select_case(_boot(DIAGNOSE), "PT-DHCP-001"))
    body = _text(at)
    assert "DHCP service appears to be globally disabled" in body
    assert "Root cause" in body
    labels = {m.label for m in at.metric}
    assert {"Violations", "Checks passed", "OSI layer", "Confidence"} <= labels


def test_mock_output_is_labelled_as_mock():
    at = _run_diagnosis(_select_case(_boot(DIAGNOSE), "C001"))
    assert "MOCK / TEST MODE" in " ".join(w.value for w in at.warning)


def test_fix_steps_are_labelled_recommendation_only():
    at = _run_diagnosis(_select_case(_boot(DIAGNOSE), "C001"))
    body = _text(at).lower()
    assert "recommended only" in body
    assert "cannot apply" in body


def test_provenance_badge_is_shown_for_the_real_case():
    at = _select_case(_boot(DIAGNOSE), "PT-DHCP-001")
    assert "Verified Packet Tracer capture" in _text(at)


def test_synthetic_case_is_flagged_as_not_reproducible():
    at = _select_case(_boot(DIAGNOSE), "C029")
    assert "NOT reproducible" in _text(at) or "not reproducible" in _text(at).lower()


def test_new_case_without_evidence_is_refused():
    at = _boot(DIAGNOSE)
    [r for r in at.radio if r.label == "Case source"][0].set_value(
        "Create a new case").run()
    [b for b in at.button if "Run rule checks" in b.label][0].click().run()
    assert any("No `show` output supplied" in e.value for e in at.error)


# -------------------------------------------------------------- review page
def _review_ready(store):
    at = AppTest.from_file(DIAGNOSE, default_timeout=120)
    at.run()
    at.sidebar.text_input(key="reviewer_name").set_value("Test Reviewer").run()
    _select_case(at, "C001")
    _run_diagnosis(at)
    review = AppTest.from_file(REVIEW, default_timeout=120)
    review.session_state["result"] = at.session_state["result"]
    review.session_state["rule_result"] = at.session_state["rule_result"]
    review.session_state["active_case"] = at.session_state["active_case"]
    review.session_state["reviewer_name"] = "Test Reviewer"
    review.run()
    assert not review.exception, review.exception
    return review


def test_review_accept_persists(isolated_store):
    at = _review_ready(isolated_store)
    [r for r in at.radio if r.label == "Decision"][0].set_value("Accepted")
    [b for b in at.button if "Record decision" in b.label][0].click().run()
    assert not at.exception, at.exception
    from app.review.store import current_reviews
    entry = current_reviews(isolated_store)["C001"]
    assert entry["review_status"] == "Accepted"
    assert entry["reviewer"] == "Test Reviewer"
    assert entry["review_source"] == "human"
    assert entry["fix_state"] == "RECOMMENDED"


def test_review_reject_requires_a_reason(isolated_store):
    at = _review_ready(isolated_store)
    [r for r in at.radio if r.label == "Decision"][0].set_value("Rejected")
    [b for b in at.button if "Record decision" in b.label][0].click().run()
    assert any("why the AI diagnosis was wrong" in e.value for e in at.error)


def test_review_edit_requires_a_corrected_root_cause(isolated_store):
    at = _review_ready(isolated_store)
    [r for r in at.radio if r.label == "Decision"][0].set_value("Edited")
    tas = {t.label: t for t in at.text_area}
    tas["Reason for the edit / rejection (required unless Accepted)"].set_value("wrong")
    [b for b in at.button if "Record decision" in b.label][0].click().run()
    assert any("corrected root cause" in e.value for e in at.error)


def test_anonymous_review_is_refused(isolated_store):
    at = _review_ready(isolated_store)
    at.sidebar.text_input(key="reviewer_name").set_value("").run()
    [r for r in at.radio if r.label == "Decision"][0].set_value("Accepted")
    [b for b in at.button if "Record decision" in b.label][0].click().run()
    assert any("Enter your name" in w.value for w in at.warning)


def test_review_queue_lists_staged_cases(isolated_store):
    at = _boot(REVIEW)
    body = _text(at)
    assert "awaiting a human decision" in body.lower()


# --------------------------------------------------------- verification page
def test_verification_page_explains_the_three_states():
    body = _text(_boot(VERIFY))
    assert "RECOMMENDED" in body and "EXECUTED" in body and "VERIFIED" in body
    assert "never applies configuration" in body


def test_verification_records_a_state(isolated_store):
    from app.review.store import current_reviews, record_review
    record_review("PT-DHCP-001", "Accepted", "Test Reviewer", store=isolated_store)
    at = AppTest.from_file(VERIFY, default_timeout=120)
    at.session_state["reviewer_name"] = "Test Reviewer"
    at.run()
    assert not at.exception, at.exception
    sb = [s for s in at.selectbox if s.label == "Case"][0]
    sb.set_value("PT-DHCP-001").run()
    state = [s for s in at.selectbox if s.label == "Fix state"][0]
    state.set_value("VERIFIED")
    [t for t in at.text_area if "What was done" in t.label][0].set_value(
        "Ran `service dhcp`; PC0 leased 192.168.10.2.")
    [b for b in at.button if "Record verification" in b.label][0].click().run()
    assert not at.exception, at.exception
    assert current_reviews(isolated_store)["PT-DHCP-001"]["fix_state"] == "VERIFIED"


# ----------------------------------------------------------- analytics page
def test_analytics_uses_correct_terminology():
    body = _text(_boot(ANALYTICS))
    assert "AI first-pass agreement" in body
    assert "Human review outcome" in body
    assert "AI vs Human Agreement" not in body


def test_analytics_labels_mock_results():
    body = _text(_boot(ANALYTICS))
    assert "MOCK / TEST EVALUATION" in body or "LIVE LLM EVALUATION" in body


def test_analytics_reports_provenance():
    at = _boot(ANALYTICS)
    labels = {m.label for m in at.metric}
    assert "Verified real captures" in labels


# --------------------------------------------------------- case library page
def test_case_library_lists_every_case(cases):
    at = _boot(LIBRARY)
    assert f"of {len(cases)} cases" in _text(at)


def test_case_library_shows_the_lab_specification():
    at = _boot(LIBRARY)
    sb = [s for s in at.selectbox if s.label == "Case"][0]
    sb.set_value("PT-DHCP-001").run()
    assert not at.exception, at.exception
    assert "PT-DHCP-001" in _text(at)


# ---------------------------------------------------------------- about page
def test_about_states_the_provenance_policy():
    body = _text(_boot(ABOUT))
    assert "verified_packet_tracer" in body
    assert "No `.pkt` files exist" in body


def test_about_documents_the_review_tiers():
    body = _text(_boot(ABOUT))
    assert "assistant-review" in body and "auto-triage" in body


# ------------------------------------------------- launching via `streamlit run`
#
# The `streamlit run` console script puts ONLY the target script's own folder on
# sys.path. It does not add the working directory -- `python -m streamlit` does,
# which is why an app that imports `app.*` can pass every AppTest above and still
# die with `ModuleNotFoundError: No module named 'app'` the moment a user runs the
# documented command. These tests reproduce the console script's sys.path exactly.

FRONTEND_DIR = config.PROJECT_ROOT / "app" / "frontend"
PAGES_DIR = FRONTEND_DIR / "pages"

ENTRYPOINTS = [FRONTEND_DIR / "streamlit_app.py"] + sorted(PAGES_DIR.glob("*.py"))


@pytest.mark.parametrize("script", ENTRYPOINTS, ids=lambda p: p.name)
def test_entrypoint_bootstraps_its_own_sys_path(script):
    """Every page must make `app` importable from its own folder alone."""
    probe = (
        "import sys, runpy, ast, pathlib\n"
        f"src = pathlib.Path({str(script)!r}).read_text()\n"
        # execute only the prologue: everything before the first `app` import
        "tree = ast.parse(src)\n"
        "cut = next(n.lineno - 1 for n in tree.body\n"
        "           if isinstance(n, ast.ImportFrom) and (n.module or '').startswith('app'))\n"
        "ns = {'__file__': " f"{str(script)!r}" "}\n"
        "exec(compile('\\n'.join(src.splitlines()[:cut]), 'prologue', 'exec'), ns)\n"
        "import app.config\n"
        "print('ok')\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    proc = subprocess.run(
        [sys.executable, "-I", "-c", probe],
        cwd=tempfile.gettempdir(),          # never the project root
        env=env,
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, (
        f"{script.name} cannot import `app` when launched the way `streamlit run` "
        f"launches it:\n{proc.stderr}"
    )
    assert "ok" in proc.stdout


def test_no_entrypoint_relies_on_the_working_directory():
    """The prologue must resolve the root from __file__, not from cwd."""
    for script in ENTRYPOINTS:
        src = script.read_text(encoding="utf-8")
        assert "_Path(__file__).resolve().parents[" in src, \
            f"{script.name} has no sys.path prologue anchored on __file__"
