"""Dataset requirements: 30+ cases, all 8 categories, every field populated."""
import pytest

from app import config

REQUIRED_FIELDS = [
    "case_id", "category", "severity", "difficulty", "osi_layer", "concept_tag",
    "symptom", "topology_note", "show_output", "expected_fault", "next_command",
    "expected_fix", "verification_command", "expected_verification",
]


def test_minimum_case_count(cases):
    assert len(cases) >= config.MIN_CASES, \
        f"the brief requires at least {config.MIN_CASES} cases, found {len(cases)}"


def test_all_required_categories_present(cases):
    covered = {c["category"] for c in cases}
    missing = set(config.REQUIRED_CATEGORIES) - covered
    assert not missing, f"missing required fault categories: {sorted(missing)}"


def test_case_ids_unique(cases):
    ids = [c["case_id"] for c in cases]
    assert len(ids) == len(set(ids)), "duplicate case_id in the dataset"


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_every_case_has_field(cases, field):
    empty = [c["case_id"] for c in cases if not str(c.get(field, "")).strip()]
    assert not empty, f"cases missing '{field}': {empty}"


def test_symptom_and_topology_are_distinct(cases):
    """Regression: an earlier generator bound these two arguments the wrong
    way round, so every symptom held a topology description."""
    same = [c["case_id"] for c in cases if c["symptom"] == c["topology_note"]]
    assert not same, f"symptom == topology_note in {same}"


def test_symptom_reads_as_an_observation(cases):
    """A symptom should describe an observed failure, not device wiring."""
    observation_words = (
        "cannot", "can't", "fail", "no ", "not ", "unable", "times out", "timed out",
        "lost", "drop", "unreachable", "intermittent", "wrong", "instead", "never",
        "reports", "receives", "succeeds", "flapping", "slow", "exposure", "reach",
    )
    bad = [c["case_id"] for c in cases
           if not any(w in c["symptom"].lower() for w in observation_words)]
    assert not bad, f"these symptoms do not describe an observed failure: {bad}"


def test_show_output_is_substantial(cases):
    thin = [c["case_id"] for c in cases if len(c["show_output"].splitlines()) < 3]
    assert not thin, f"cases with too little evidence to diagnose: {thin}"


def test_evidence_files_exist_and_match(cases):
    for c in cases:
        path = config.SHOW_OUTPUT_DIR / f"{c['case_id']}.txt"
        assert path.exists(), f"missing evidence file for {c['case_id']}"
        body = path.read_text(encoding="utf-8")
        assert c["show_output"].strip() in body, \
            f"{path.name} does not match cases.csv show_output"


VALID_PROVENANCE = {
    "verified_packet_tracer",
    "reproducible_lab_scenario",
    "synthetic_evaluation",
}


def test_every_case_declares_a_valid_provenance_tier(cases):
    bad = [(c["case_id"], c.get("provenance")) for c in cases
           if c.get("provenance") not in VALID_PROVENANCE]
    assert not bad, f"cases with an invalid provenance tier: {bad}"


def test_only_real_lab_cases_claim_verified_provenance(cases):
    """A case may only claim verified_packet_tracer if a real-lab folder with
    screenshots backs it. This is the guard against the dataset quietly
    upgrading its own provenance."""
    from app import config
    for c in cases:
        if c.get("provenance") != "verified_packet_tracer":
            continue
        folder = config.PROJECT_ROOT / c["lab_folder"]
        assert folder.is_dir(), f"{c['case_id']} claims verified provenance, no folder"
        assert (folder / "metadata.json").exists()
        shots = list((folder / "screenshots").glob("*.png"))
        assert shots, f"{c['case_id']} claims verified provenance but has no screenshots"


def test_at_least_one_verified_real_case_exists(cases):
    verified = [c["case_id"] for c in cases
                if c.get("provenance") == "verified_packet_tracer"]
    assert verified, "no verified Packet Tracer case in the dataset"


def test_source_is_an_alias_of_provenance(cases):
    assert all(c.get("source") == c.get("provenance") for c in cases)


def test_csv_and_json_agree(cases):
    import csv
    with config.CASES_CSV.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(cases)
    assert [r["case_id"] for r in rows] == [c["case_id"] for c in cases]
