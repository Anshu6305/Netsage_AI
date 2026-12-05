"""
Cross-artefact consistency audit.

These tests exist because the earlier version of this project contained
contradictions between the CSV, the AI responses, the review log, the
dashboard and the README. Every number a reader can see must trace back
to the same source data.
"""
import csv
import json
import pathlib
import re
import sys

import pytest

from app import config
from app.review import store as review_store


@pytest.fixture(scope="module")
def ai_rows():
    if not config.AI_RESPONSES_CSV.exists():
        pytest.skip("no AI responses; run scripts/run_diagnosis.py")
    return list(csv.DictReader(config.AI_RESPONSES_CSV.open(encoding="utf-8")))


@pytest.fixture(scope="module")
def evaluation():
    if not config.EVAL_JSON.exists():
        pytest.skip("no evaluation; run scripts/run_evaluation.py")
    return json.loads(config.EVAL_JSON.read_text(encoding="utf-8"))


def test_case_ids_agree_across_artefacts(cases, ai_rows, run_record):
    dataset = {c["case_id"] for c in cases}
    assert {r["case_id"] for r in ai_rows} <= dataset
    assert {r["case_id"] for r in run_record["results"]} <= dataset


def test_every_case_has_an_ai_response(cases, ai_rows):
    missing = {c["case_id"] for c in cases} - {r["case_id"] for r in ai_rows}
    assert not missing, f"cases with no recorded diagnosis: {sorted(missing)}"


def test_review_log_only_references_real_cases(cases):
    if not config.REVIEW_LOG_CSV.exists():
        pytest.skip("no review log yet")
    dataset = {c["case_id"] for c in cases}
    rows = list(csv.DictReader(config.REVIEW_LOG_CSV.open(encoding="utf-8")))
    unknown = {r["case_id"] for r in rows} - dataset
    assert not unknown, f"review log references unknown cases: {sorted(unknown)}"


def test_evaluation_totals_match_the_run(evaluation, run_record):
    assert evaluation["totals"]["total_cases"] == len(run_record["results"])
    assert evaluation["provenance"]["provider"] == run_record["provider"]
    assert evaluation["provenance"]["is_mock"] == run_record["is_mock"]


def test_evaluation_review_counts_match_the_store(evaluation):
    counts = review_store.status_counts()
    sources = review_store.source_counts()
    assert evaluation["human_review"]["reviewed_by_human"] == sources.get("human", 0)
    total_decisions = sum(counts.values())
    auto = evaluation["human_review"]["auto_triage_only"]["count"]
    assert evaluation["human_review"]["reviewed_by_human"] + auto == total_decisions


def test_ai_response_mock_flag_matches_the_run(ai_rows, run_record):
    expected = str(run_record["is_mock"])
    assert all(r["is_mock"] == expected for r in ai_rows)


def test_dashboard_reflects_the_same_case_count(cases):
    openpyxl = pytest.importorskip("openpyxl")
    if not config.DASHBOARD_XLSX.exists():
        pytest.skip("no dashboard; run scripts/build_dashboard.py")
    wb = openpyxl.load_workbook(config.DASHBOARD_XLSX)
    raw = wb["Raw Data"]
    assert raw.max_row - 1 == len(cases), \
        "the dashboard's Raw Data sheet has a different case count than cases.csv"


# Phrases that legitimately name a number other than the dataset size: the
# requirement's own floor, and references to the dataset's earlier size.
_QUALIFIER = re.compile(
    r"(?:at least|minimum|min\.|below|under|fewer than|more than|keep the|keep|"
    r"retain|retained|earlier|previous|previously|superseded|was|were|from)\s*$",
    re.I)


def _asserted_case_counts(text: str, actual: int) -> set[int]:
    """Case counts a document asserts about THIS dataset.

    A count preceded by a qualifier ("at least 30 cases", "the earlier 32
    cases") is talking about the requirement or about history, not claiming
    the dataset's current size, so it is not a contradiction.
    """
    wrong = set()
    for m in re.finditer(r"\b(\d{2})\s+(?:troubleshooting\s+)?cases\b", text):
        n = int(m.group(1))
        if n == actual or n < 30:
            continue
        preceding = text[max(0, m.start() - 40):m.start()]
        if _QUALIFIER.search(preceding):
            continue
        wrong.add(n)
    return wrong


def test_readme_case_count_matches_the_dataset(cases):
    text = (config.PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    bogus = _asserted_case_counts(text, len(cases))
    assert not bogus, (f"README claims {sorted(bogus)} cases but the dataset has "
                       f"{len(cases)}")


def test_no_case_claims_real_packet_tracer_provenance(cases):
    """The dataset is synthetic. Nothing may imply otherwise."""
    text = (config.PROJECT_ROOT / "README.md").read_text(encoding="utf-8").lower()
    forbidden = [
        "captured from packet tracer", "extracted from .pkt", "extracted from packet tracer",
        "captured from real", "from our packet tracer labs",
    ]
    found = [p for p in forbidden if p in text]
    assert not found, f"README makes a false provenance claim: {found}"


# ---------------------------------------------------------------------------
# Secret scanning
#
# Directories that hold code we did not write. Skipping them is not a weakening
# of the scan: a credential inside an installed package is that package's
# problem, it is never committed by this project, and every one of these
# directories is already git-ignored.
#
# This exclusion exists because of a real false positive. Pillow ships its
# default font as a base64 blob inside `PIL/ImageFont.py`, and a 20-character
# run inside that blob happens to begin with the AWS access-key prefix followed
# by sixteen upper-case alphanumerics - matching the AWS pattern exactly.
# Anyone who created a virtualenv inside the project root saw the security test
# fail on a dependency. (The literal is deliberately not reproduced here: this
# file is itself scanned, and quoting it would trip the very check it explains.)
DEPENDENCY_DIRS = frozenset({
    ".venv", "venv", "env", ".env.d", "virtualenv",          # virtualenvs
    "site-packages", "dist-packages", "node_modules",         # installed deps
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".tox", ".nox", ".eggs", "build", "dist",                 # build output
    ".git", ".hg", ".svn",                                    # VCS metadata
})

# Directories of ours that hold generated artefacts or large binaries. These are
# still OURS, so they are scanned - only `demo` is skipped, because it holds a
# multi-hundred-megabyte video that no text scan can meaningfully read.
BINARY_DIRS = frozenset({"demo"})

SECRET_PATTERNS = {
    "OpenAI key": r"sk-[A-Za-z0-9]{20,}",
    "Anthropic key": r"sk-ant-[A-Za-z0-9\-_]{20,}",
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{30,}",
    "Slack token": r"xox[baprs]-[A-Za-z0-9\-]{10,}",
    "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}

SCANNED_SUFFIXES = frozenset({".py", ".md", ".json", ".csv", ".txt", ".ini",
                              ".example", ".yml", ".yaml", ".cfg", ".toml", ".jsonl"})


def _is_dependency_path(relative: pathlib.Path) -> bool:
    """True if any component of the path is a dependency/generated directory."""
    return bool(set(relative.parts) & DEPENDENCY_DIRS)


def scan_for_secrets(root) -> list[tuple[str, str]]:
    """Scan a tree for committed credentials.

    Returns [(relative path, pattern name)]. Dependency and build directories
    are skipped; everything else the project actually owns is scanned,
    including `data/`, which an earlier version of this check excluded far too
    broadly.
    """
    root = pathlib.Path(root)
    findings: list[tuple[str, str]] = []
    compiled = {name: re.compile(pat) for name, pat in SECRET_PATTERNS.items()}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in SCANNED_SUFFIXES:
            continue
        relative = path.relative_to(root)
        if _is_dependency_path(relative) or set(relative.parts) & BINARY_DIRS:
            continue
        body = path.read_text(encoding="utf-8", errors="ignore")
        for name, pattern in compiled.items():
            if pattern.search(body):
                findings.append((str(relative), name))
    return findings


def test_no_api_keys_committed():
    """No credential may appear in this project's own source."""
    offenders = scan_for_secrets(config.PROJECT_ROOT)
    assert not offenders, f"possible credential in: {offenders}"


def test_secret_scan_ignores_dependency_directories(tmp_path):
    """A virtualenv inside the project root must not fail the security test.

    Reproduces the exact false positive that prompted this: Pillow's
    `ImageFont.py` embeds a base64 font blob whose characters happen to match
    the AWS access-key pattern. The offending substring is rebuilt at run time
    rather than written out, because this file is scanned too.
    """
    blob = "AKIA" + "AQAAAAAABAAHAM0A"          # rebuilt PIL substring
    for directory in (".venv/lib/python3.14/site-packages/PIL",
                      "venv/lib/site-packages/boto3",
                      "env/lib/python3.11/site-packages/requests",
                      "node_modules/some-pkg",
                      "build/lib/pkg",
                      ".tox/py311/lib/site-packages/x"):
        target = tmp_path / directory
        target.mkdir(parents=True)
        (target / "ImageFont.py").write_text(
            f'FONT_DATA = "AAAAWAQ4AAQAAAAAAAAATACgAAQ{blob}AQAAAAAABQA8AU8A"\n',
            encoding="utf-8")

    assert scan_for_secrets(tmp_path) == [], (
        "the scan must ignore credentials inside installed dependencies")


def test_secret_scan_still_detects_secrets_in_project_files(tmp_path):
    """The exclusion must not blind the scan to the project's own files.

    Each secret is assembled at run time so this test file never contains a
    literal that would trip the scan of the real repository.
    """
    (tmp_path / "app").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "docs").mkdir()

    planted = {
        "app/config.py": ("OPENAI_API_KEY = \"sk-" + "a" * 32 + "\"", "OpenAI key"),
        "data/notes.md": ("aws key: AKIA" + "ABCDEFGHIJKLMNOP", "AWS access key"),
        "docs/setup.txt": ("token=gh" + "p_" + "b" * 36, "GitHub token"),
        "settings.json": ('{"anthropic": "sk-ant-' + "c" * 32 + '"}', "Anthropic key"),
    }
    for name, (content, _) in planted.items():
        (tmp_path / name).write_text(content, encoding="utf-8")

    found = scan_for_secrets(tmp_path)
    found_paths = {f[0].replace("\\", "/") for f in found}
    for name in planted:
        assert name in found_paths, f"the scan failed to detect the secret in {name}"

    # `data/` in particular: an earlier version of this check skipped that whole
    # directory, so a credential committed there would have gone unnoticed.
    assert "data/notes.md" in found_paths


def test_secret_scan_covers_the_projects_real_directories():
    """Guards against the exclusion list quietly growing to cover our own code."""
    for own in ("app", "data", "scripts", "tests", "prompts"):
        assert own not in DEPENDENCY_DIRS, (
            f"'{own}' is this project's own source and must always be scanned")
    assert (config.PROJECT_ROOT / "app").is_dir()
    scanned_roots = {
        pathlib.Path(f).parts[0]
        for f in [str(p.relative_to(config.PROJECT_ROOT))
                  for p in config.PROJECT_ROOT.rglob("*.py")
                  if p.is_file()
                  and not _is_dependency_path(p.relative_to(config.PROJECT_ROOT))]
    }
    assert {"app", "tests", "scripts"} <= scanned_roots


def test_env_file_is_gitignored():
    ignored = (config.PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in ignored
    assert (config.PROJECT_ROOT / ".env.example").exists()
    example = (config.PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    for line in example.splitlines():
        if "API_KEY" in line and "=" in line:
            assert line.strip().endswith("="), \
                f".env.example must not carry a value: {line}"


def test_prompt_file_and_loader_are_in_sync():
    from app.ai.prompt import load_system_prompt
    prompt = load_system_prompt()
    for key in ("case_id", "root_cause", "osi_layer", "confidence", "evidence",
                "next_command", "fix_steps"):
        assert key in prompt, f"the prompt no longer requires '{key}' in the JSON schema"
    assert "human" in prompt.lower(), "the prompt must require human review"


def test_scripts_are_importable():
    """Catches broken imports in the runnable scripts."""
    import importlib.util
    for name in ("run_diagnosis", "run_rule_checker", "run_evaluation",
                 "seed_reviews", "build_dashboard", "build_responsible_ai_log"):
        path = config.PROJECT_ROOT / "scripts" / f"{name}.py"
        assert path.exists(), f"missing script {name}.py"
        spec = importlib.util.spec_from_file_location(f"_script_{name}", path)
        module = importlib.util.module_from_spec(spec)
        import sys as _sys
        _sys.path.insert(0, str(config.PROJECT_ROOT / "scripts"))
        spec.loader.exec_module(module)
        assert hasattr(module, "main")


# =========================================================================
# Cross-artefact checks added with the real Packet Tracer case, the
# provenance tiers and the three review tiers.
# =========================================================================

def test_dashboard_case_count_matches_everything_else(cases, evaluation):
    openpyxl = pytest.importorskip("openpyxl")
    if not config.DASHBOARD_XLSX.exists():
        pytest.skip("no dashboard")
    wb = openpyxl.load_workbook(config.DASHBOARD_XLSX)
    assert wb["Raw Data"].max_row - 1 == len(cases)
    assert evaluation["totals"]["total_cases"] == len(cases)


def test_dashboard_has_every_required_sheet():
    openpyxl = pytest.importorskip("openpyxl")
    if not config.DASHBOARD_XLSX.exists():
        pytest.skip("no dashboard")
    wb = openpyxl.load_workbook(config.DASHBOARD_XLSX)
    for sheet in ("Dashboard", "Raw Data", "Evaluation", "Human Review",
                  "Case Summary", "Rule Checker", "Notes"):
        assert sheet in wb.sheetnames, f"workbook is missing the {sheet} sheet"


def test_dashboard_uses_corrected_terminology():
    """The earlier workbook said 'AI vs Human Agreement' for a metric that
    compared the AI against the answer key. That phrasing must not return."""
    openpyxl = pytest.importorskip("openpyxl")
    if not config.DASHBOARD_XLSX.exists():
        pytest.skip("no dashboard")
    wb = openpyxl.load_workbook(config.DASHBOARD_XLSX)
    text = " ".join(
        str(cell.value) for sheet in wb.sheetnames for row in wb[sheet].iter_rows()
        for cell in row if cell.value is not None).lower()
    assert "ai vs human agreement" not in text
    assert "ai first-pass agreement" in text
    assert "human correction rate" in text


def test_provenance_is_consistent_between_dataset_and_evaluation(cases, evaluation):
    from collections import Counter
    dataset = Counter(c.get("provenance") for c in cases)
    assert evaluation.get("case_provenance") == dict(dataset)


def test_review_log_provenance_and_tiers_are_valid():
    if not config.REVIEW_LOG_CSV.exists():
        pytest.skip("no review log")
    rows = list(csv.DictReader(config.REVIEW_LOG_CSV.open(encoding="utf-8")))
    for row in rows:
        assert row["review_source"] in review_store.VALID_SOURCE
        assert row["review_status"] in review_store.VALID_STATUS
        assert row.get("fix_state", "RECOMMENDED") in review_store.VALID_FIX_STATE


def test_no_staged_entry_claims_a_named_human_reviewer():
    """A staged entry must not carry a person's name — that is the line
    between 'staged for review' and 'reviewed'."""
    for entry in review_store.current_reviews().values():
        if entry.get("review_source") == "human":
            continue
        reviewer = entry.get("reviewer", "")
        assert reviewer.startswith("(") or reviewer == "", \
            f"{entry['case_id']} is staged as {entry['review_source']} but names " \
            f"reviewer {reviewer!r}"


def test_responsible_ai_log_matches_the_review_store():
    if not config.RESPONSIBLE_AI_LOG.exists():
        pytest.skip("no responsible AI log")
    text = config.RESPONSIBLE_AI_LOG.read_text(encoding="utf-8")
    reviews = review_store.current_reviews()
    corrected = [cid for cid, r in reviews.items()
                 if r.get("review_status") in ("Edited", "Rejected")]
    for cid in corrected:
        assert cid in text, f"{cid} was corrected but is absent from the responsible AI log"
    assert f"Not accepted as-is: **{len(corrected)}**" in text
    # The log's "Of those" line is scoped to the corrected cases, not to every
    # review in the store, so count the same population the sentence describes.
    human_corrected = [cid for cid in corrected
                       if reviews[cid].get("review_source") == "human"]
    assert f"confirmed by a named human reviewer: **{len(human_corrected)}**" in text
    staged_corrected = len(corrected) - len(human_corrected)
    assert staged_corrected == len(
        [cid for cid in corrected if cid not in review_store.human_reviews()]
    ), "human/staged split of the corrected cases disagrees with the review store"


def test_lab_specs_exist_for_every_case(cases):
    base = config.DATA_DIR / "reproducible_labs"
    if not base.exists():
        pytest.skip("lab specs not generated")
    for c in cases:
        folder = base / c["case_id"]
        assert folder.is_dir(), f"no lab spec folder for {c['case_id']}"
        for name in ("README.md", "topology.md", "fault_injection.md",
                     "show_commands.txt", "evidence.txt", "expected_result.md"):
            assert (folder / name).exists(), f"{c['case_id']}/{name} missing"


def test_lab_specs_state_their_provenance_honestly(cases):
    base = config.DATA_DIR / "reproducible_labs"
    if not base.exists():
        pytest.skip("lab specs not generated")
    for c in cases:
        body = (base / c["case_id"] / "README.md").read_text(encoding="utf-8")
        assert f"`{c['provenance']}`" in body
        if c["provenance"] == "synthetic_evaluation":
            assert "NOT reproducible" in body


def test_no_synthetic_case_is_described_as_captured(cases):
    """Only the verified case may use capture language about itself."""
    forbidden = ("captured from a real", "transcribed from screenshots",
                 "screenshots of that session")
    for c in cases:
        if c.get("provenance") == "verified_packet_tracer":
            continue
        blob = (c.get("reproduction_note", "") + " " + c.get("topology_note", "")).lower()
        for phrase in forbidden:
            assert phrase not in blob, \
                f"{c['case_id']} ({c['provenance']}) uses capture language: {phrase!r}"


def test_docs_do_not_overstate_the_dataset(cases):
    """Every document that names a case count must name the right one."""
    n = len(cases)
    for name in ("README.md", "COMPLIANCE.md", "DEMO_GUIDE.md"):
        path = config.PROJECT_ROOT / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        wrong = _asserted_case_counts(text, n)
        assert not wrong, f"{name} claims {sorted(wrong)} cases; the dataset has {n}"


def test_real_case_evidence_file_matches_the_dataset_row(case_index):
    """The standalone evidence file and cases.csv must not drift apart."""
    case = case_index["PT-DHCP-001"]
    path = config.SHOW_OUTPUT_DIR / "PT-DHCP-001.txt"
    assert path.exists()
    assert "no service dhcp" in path.read_text(encoding="utf-8")
    assert case["show_output"].strip() in path.read_text(encoding="utf-8")



def _collect_test_node_ids() -> list[str]:
    """Node ids of every test in the suite, as pytest itself reports them.

    `-q` is passed explicitly: without it `--collect-only` prints a verbose
    tree rather than one node id per line, so the count would depend on
    whatever `pytest.ini` happens to set in `addopts`.
    """
    import subprocess
    out = subprocess.run(
        [sys.executable, "-m", "pytest", str(config.PROJECT_ROOT / "tests"),
         "--collect-only", "-q", "-p", "no:cacheprovider"],
        capture_output=True, text=True, cwd=str(config.PROJECT_ROOT)).stdout
    return [l.strip() for l in out.splitlines()
            if "::" in l and l.strip().startswith("tests/")]


def test_documented_test_count_matches_reality():
    """The brief is explicit: if there are 102 tests, do not document 112.

    Collects the suite and compares against every "N tests" claim in the docs.
    Collection must be environment-independent - see the note in
    tests/test_frontend.py - so this number is the same on any machine whether
    or not the optional UI dependency is installed.
    """
    import subprocess
    out = subprocess.run(
        [sys.executable, "-m", "pytest", str(config.PROJECT_ROOT / "tests"),
         "--collect-only", "-q", "-p", "no:cacheprovider"],
        capture_output=True, text=True, cwd=str(config.PROJECT_ROOT)).stdout
    actual = len([l for l in out.splitlines() if "::" in l and l.strip().startswith("tests/")])
    assert actual > 0, "could not collect the test suite"

    # Per-file counts appear in parentheses, e.g. "`test_frontend.py` (31 tests)".
    # Those are not claims about the whole suite, so only unparenthesised counts
    # are treated as totals.
    total_claim = re.compile(r"(?<!\()\b(\d{2,4})\s+tests\b")
    stated_anywhere = False
    for name in ("README.md", "COMPLIANCE.md", "docs/ARCHITECTURE.md"):
        path = config.PROJECT_ROOT / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        claimed = {int(m) for m in total_claim.findall(text)}
        wrong = {c for c in claimed if c != actual}
        assert not wrong, (f"{name} documents {sorted(wrong)} tests; the suite actually "
                           f"collects {actual}")
        stated_anywhere = stated_anywhere or actual in claimed

    assert stated_anywhere, (
        f"no document states the suite size. It is {actual}; say so in README.md.")


def test_collection_does_not_depend_on_optional_dependencies():
    """The suite must collect the same number of tests on every machine.

    An `importorskip` at module level makes a whole file vanish from
    collection when its dependency is missing, so the suite size - and
    therefore the documented count - changes with the environment. This test
    fails if that pattern is reintroduced at module scope.
    """
    import ast

    tests_dir = config.PROJECT_ROOT / "tests"
    offenders = []
    for path in sorted(tests_dir.glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # Only real calls at module scope count. A mention inside a docstring is
        # documentation, and a call inside a test function is fine - that test
        # is still collected and merely skips at run time.
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Call)
                        and isinstance(sub.func, ast.Attribute)
                        and sub.func.attr == "importorskip"):
                    offenders.append(f"{path.name}:{sub.lineno}")
    assert not offenders, (
        "module-level pytest.importorskip changes how many tests are collected "
        f"depending on the environment: {offenders}. Use "
        "`pytestmark = pytest.mark.skipif(...)` so the tests still collect and "
        "are reported as skipped.")


def test_docs_explain_the_skipped_tests():
    """If tests can be skipped, the docs must say which and why - a reader
    comparing their own run against the documented number needs to know."""
    readme = (config.PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "skipped" in readme.lower(), (
        "README does not mention that the frontend tests skip without Streamlit; "
        "a reader running the suite in a bare environment would see a different "
        "pass count and think the documentation is wrong.")


def test_documented_per_file_test_counts_are_right():
    """Per-file counts quoted in COMPLIANCE.md must match the real files."""
    import subprocess
    from collections import Counter
    out = subprocess.run(
        [sys.executable, "-m", "pytest", str(config.PROJECT_ROOT / "tests"),
         "--collect-only", "-q", "-p", "no:cacheprovider"],
        capture_output=True, text=True, cwd=str(config.PROJECT_ROOT)).stdout
    per_file = Counter(l.strip().split("::")[0].split("/")[-1]
                       for l in out.splitlines() if "::" in l)
    path = config.PROJECT_ROOT / "COMPLIANCE.md"
    if not path.exists():
        pytest.skip("no COMPLIANCE.md")
    text = path.read_text(encoding="utf-8")
    for filename, claimed in re.findall(r"(test_\w+\.py)`?\s*\((\d+)\s+tests\)", text):
        assert per_file.get(filename) == int(claimed), (
            f"COMPLIANCE.md says {filename} has {claimed} tests; it has "
            f"{per_file.get(filename)}")


def test_dashboard_provenance_note_matches_the_dataset(cases):
    """The Notes sheet previously carried a hardcoded 'All 32 cases are
    SYNTHETIC' line that became false the moment a real capture was added.
    Every claim on that sheet must derive from live data."""
    openpyxl = pytest.importorskip("openpyxl")
    if not config.DASHBOARD_XLSX.exists():
        pytest.skip("no dashboard")
    from collections import Counter
    wb = openpyxl.load_workbook(config.DASHBOARD_XLSX)
    notes = " ".join(str(c.value) for row in wb["Notes"].iter_rows()
                     for c in row if c.value is not None)

    assert f"{len(cases)} cases" in notes, (
        f"the Notes sheet does not state the real case count ({len(cases)})")
    counts = Counter(c.get("provenance") for c in cases)
    verified = counts.get("verified_packet_tracer", 0)
    if verified:
        assert f"{verified} captured from a real Packet Tracer session" in notes
        assert "All 33 cases are SYNTHETIC" not in notes
        assert "SYNTHETIC lab scenarios" not in notes, (
            "the Notes sheet calls the whole dataset synthetic while it contains "
            "a verified real capture")


def test_no_document_calls_the_whole_dataset_synthetic(cases):
    """With a verified capture in the dataset, a blanket 'all cases are
    synthetic' claim is false in the other direction - understating provenance
    is still a documentation error.

    Only assertions count. A quoted historical reference ("the sheet
    previously said ...") is describing a fixed bug, not making the claim.
    """
    verified = [c["case_id"] for c in cases
                if c.get("provenance") == "verified_packet_tracer"]
    if not verified:
        pytest.skip("no verified case in the dataset")

    blanket = re.compile(r"all \d+ cases (?:in [\w/\.]+ )?are synthetic", re.I)
    historical = re.compile(
        r"(?:said|says|carried|previously|earlier|was|were|old|hardcoded|former)\W{0,20}$",
        re.I)

    offenders = []
    for path in sorted(config.PROJECT_ROOT.rglob("*.md")):
        if "reproducible_labs" in str(path):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in blanket.finditer(text):
            preceding = text[max(0, m.start() - 60):m.start()]
            if historical.search(preceding):
                continue
            offenders.append(f"{path.relative_to(config.PROJECT_ROOT)}:"
                             f"{text[:m.start()].count(chr(10)) + 1}")
    assert not offenders, f"blanket 'all cases are synthetic' claim in: {offenders}"
