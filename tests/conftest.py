import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import config  # noqa: E402


@pytest.fixture(scope="session")
def cases():
    return json.loads(config.CASES_JSON.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def case_index(cases):
    return {c["case_id"]: c for c in cases}


@pytest.fixture(scope="session")
def control_case():
    return json.loads(
        (config.SNAPSHOT_DIR / "control_case.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def run_record():
    path = config.RUNS_DIR / "latest_run.json"
    if not path.exists():
        pytest.skip("no recorded run; run scripts/run_diagnosis.py first")
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def temp_store(tmp_path):
    return tmp_path / "review_store.jsonl"
