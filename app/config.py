"""
NetSage AI - central configuration and path resolution.

Everything that needs a file path or a runtime setting goes through this
module, so nothing in the codebase hardcodes an absolute or
platform-specific path. All paths are derived from this file's location,
which makes the project runnable from any working directory on any OS.
"""
from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------- paths
APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent

DATA_DIR = PROJECT_ROOT / "data"
CASES_CSV = DATA_DIR / "cases.csv"
CASES_JSON = DATA_DIR / "cases.json"
SHOW_OUTPUT_DIR = DATA_DIR / "show_outputs"
SNAPSHOT_DIR = DATA_DIR / "snapshots"
SNAPSHOTS_JSON = SNAPSHOT_DIR / "snapshots.json"
RUNS_DIR = DATA_DIR / "runs"

PROMPT_DIR = PROJECT_ROOT / "prompts"
DIAGNOSE_PROMPT = PROMPT_DIR / "diagnose_prompt.md"

RULE_DIR = PROJECT_ROOT / "rule_checker"
RULE_FINDINGS_JSON = RULE_DIR / "findings.json"
RULE_REPORT_TXT = RULE_DIR / "rule_checker_output.txt"

AI_DIR = PROJECT_ROOT / "ai_diagnosis"
AI_RESPONSES_CSV = AI_DIR / "ai_responses.csv"
AI_RESPONSES_JSON = AI_DIR / "ai_responses.json"

REVIEW_DIR = PROJECT_ROOT / "human_review"
REVIEW_LOG_CSV = REVIEW_DIR / "review_log.csv"
REVIEW_STORE_JSONL = REVIEW_DIR / "review_store.jsonl"
RESPONSIBLE_AI_LOG = REVIEW_DIR / "responsible_ai_log.md"

EVAL_DIR = DATA_DIR / "evaluation"
EVAL_JSON = EVAL_DIR / "evaluation.json"
EVAL_MD = EVAL_DIR / "evaluation_report.md"

DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
DASHBOARD_XLSX = DASHBOARD_DIR / "NetSage_AI_Dashboard.xlsx"

for _d in (SHOW_OUTPUT_DIR, SNAPSHOT_DIR, RUNS_DIR, EVAL_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------- env vars
def _load_dotenv() -> None:
    """Load PROJECT_ROOT/.env if python-dotenv is installed.

    Falls back to a tiny hand-rolled parser so the project still works
    when python-dotenv is not available. Never raises.
    """
    env_path = PROJECT_ROOT / ".env"
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(env_path, override=False)
        return
    except Exception:
        pass
    if not env_path.exists():
        return
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    except OSError:
        pass


_load_dotenv()


def env(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return default if value is None or value == "" else value


def env_float(name: str, default: float) -> float:
    try:
        return float(env(name, str(default)))
    except ValueError:
        return default


def env_int(name: str, default: int) -> int:
    try:
        return int(float(env(name, str(default))))
    except ValueError:
        return default


# --------------------------------------------------------- ai settings
PROVIDER = env("NETSAGE_PROVIDER", "mock").strip().lower()
MODEL = env("NETSAGE_MODEL", "").strip()
TEMPERATURE = env_float("NETSAGE_TEMPERATURE", 0.0)
TIMEOUT = env_int("NETSAGE_TIMEOUT", 60)

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-5",
    "mock": "netsage-mock-heuristic-v1",
}

# Categories the assignment requires the dataset to cover.
REQUIRED_CATEGORIES = [
    "VLAN", "Gateway", "DHCP", "DNS", "Routing", "ACL", "NAT", "Wireless",
]
MIN_CASES = 30

VALID_CONFIDENCE = ["low", "medium", "high"]
VALID_REVIEW_STATUS = ["Accepted", "Edited", "Rejected"]
