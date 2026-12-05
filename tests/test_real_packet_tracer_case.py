"""
The verified Packet Tracer case, PT-DHCP-001.

This is the only case in the project backed by a real captured session, so it
gets its own suite: the folder, the screenshots, the transcribed evidence, the
deterministic finding, the before/after control, and the end-to-end pipeline.
"""
import json
import re

import pytest

from app import config
from app.ai.providers import MockProvider
from app.ai.pipeline import diagnose_case
from app.rules.checks import check_case
from app.services import case_service, diagnosis_service

CASE_ID = "PT-DHCP-001"
FOLDER = config.DATA_DIR / "real_lab_cases" / CASE_ID


@pytest.fixture(scope="module")
def real_case():
    try:
        return case_service.get_case(CASE_ID)
    except case_service.CaseNotFound:
        pytest.fail(f"{CASE_ID} is not in the dataset — run data/build_cases.py")


@pytest.fixture(scope="module")
def metadata():
    return json.loads((FOLDER / "metadata.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------- the material
def test_case_folder_exists_with_all_its_parts():
    assert FOLDER.is_dir()
    for name in ("metadata.json", "README.md", "lab_spec.md", "commands.txt"):
        assert (FOLDER / name).exists(), f"missing {name}"
    assert (FOLDER / "evidence" / "router_broken_state.txt").exists()
    assert (FOLDER / "evidence" / "router_healthy_baseline.txt").exists()
    assert (FOLDER / "screenshots" / "MANIFEST.md").exists()


def test_original_instructions_are_preserved_unmodified():
    """The lab instructions supplied with the case must not be rewritten."""
    text = (FOLDER / "commands.txt").read_text(encoding="utf-8")
    for expected in ("Cisco 1841 Router", "2960-24TT", "no service dhcp",
                     "ip dhcp pool TESTPOOL", "DHCP request failed.",
                     "show running-config | include dhcp"):
        assert expected in text, f"commands.txt no longer contains {expected!r}"


def test_all_twelve_screenshots_are_present(real_case):
    shots = case_service.screenshots_for(real_case)
    assert len(shots) == 12, f"expected 12 screenshots, found {len(shots)}"
    assert any("PRIMARY_EVIDENCE" in p.name for p in shots)


def test_screenshot_manifest_maps_every_image_to_its_original(real_case):
    manifest = (FOLDER / "screenshots" / "MANIFEST.md").read_text(encoding="utf-8")
    for shot in case_service.screenshots_for(real_case):
        assert shot.name in manifest, f"{shot.name} is not listed in MANIFEST.md"
    # every original capture-time filename is recorded, so the rename is reversible
    originals = re.findall(r"Screenshot 2026-08-25 \d{6}\.png", manifest)
    assert len(set(originals)) == 12, (
        f"expected 12 distinct original filenames in the manifest, found "
        f"{len(set(originals))}")


def test_screenshots_are_real_png_files(real_case):
    for shot in case_service.screenshots_for(real_case):
        head = shot.read_bytes()[:8]
        assert head == b"\x89PNG\r\n\x1a\n", f"{shot.name} is not a PNG"
        assert shot.stat().st_size > 5_000, f"{shot.name} is implausibly small"


# ---------------------------------------------------------------- provenance
def test_case_is_the_only_verified_provenance(real_case, cases):
    assert real_case["provenance"] == "verified_packet_tracer"
    verified = [c["case_id"] for c in cases
                if c.get("provenance") == "verified_packet_tracer"]
    assert verified == [CASE_ID]


def test_no_pkt_file_is_claimed(metadata):
    """No .pkt exists. The metadata must say so rather than implying otherwise."""
    assert metadata["pkt_file_available"] is False
    note = metadata["pkt_file_note"].lower()
    assert "none can be generated" in note or "cannot be generated" in note
    assert not list(FOLDER.rglob("*.pkt"))


def test_evidence_is_declared_as_transcribed(metadata):
    note = metadata["provenance_note"].lower()
    assert "transcribed" in note and "screenshot" in note


# ------------------------------------------------------------------ evidence
def test_transcribed_evidence_contains_the_real_command_output(real_case):
    out = real_case["show_output"]
    assert "Router#show running-config | include dhcp" in out
    assert "no service dhcp" in out
    assert "ip dhcp pool TESTPOOL" in out
    assert "Router#show ip dhcp pool" in out
    assert "192.168.10.1" in out and "192.168.10.254" in out


def test_evidence_banner_is_stripped_from_the_dataset_row(real_case):
    """The provenance banner in the evidence file is documentation, not device
    output, and must never reach the parser or the model."""
    assert not real_case["show_output"].lstrip().startswith("!")
    assert "Provenance:" not in real_case["show_output"]


def test_parser_recognises_the_real_commands(real_case):
    commands = diagnosis_service.run_rule_checks(real_case)["commands"]
    joined = " | ".join(commands)
    assert "show ip interface brief" in joined
    assert "show running-config | include dhcp" in joined
    assert "show ip dhcp pool" in joined


# -------------------------------------------------------------- rule checker
def test_rule_checker_identifies_dhcp_service_disabled(real_case):
    _, findings = check_case(real_case)
    hits = [f for f in findings
            if f["check"] == "dhcp_service_disabled" and f["status"] == "FAIL"]
    assert hits, "the deterministic checker did not identify the DHCP service fault"
    assert hits[0]["severity"] == "CRITICAL"
    assert "no service dhcp" in hits[0]["evidence"]


def test_rule_checker_headline_matches_the_expected_verdict(real_case):
    """The reference run of this case returned
    '[critical] DHCP service appears to be globally disabled.'"""
    result = diagnosis_service.run_rule_checks(real_case)
    headline = diagnosis_service.headline(result["findings"])
    assert headline.startswith("[critical]")
    assert "DHCP service appears to be globally disabled" in headline


def test_the_dhcp_fault_is_the_only_finding(real_case):
    """Idle, unaddressed interfaces are shut by default. Reporting them would
    bury the one finding that matters."""
    _, findings = check_case(real_case)
    fails = [f for f in findings if f["status"] == "FAIL"]
    assert len(fails) == 1, f"expected exactly one finding, got {[f['check'] for f in fails]}"
    assert fails[0]["check"] == "dhcp_service_disabled"


def test_healthy_baseline_produces_no_findings(real_case):
    """The before/after control. The same topology captured before the fault
    must produce zero violations — that is what proves the finding above is
    real and not a parser artefact."""
    baseline = dict(real_case)
    baseline["show_output"] = real_case["baseline_output"]
    baseline["case_id"] = f"{CASE_ID}-BASELINE"
    _, findings = check_case(baseline)
    fails = [f for f in findings if f["status"] == "FAIL"]
    assert not fails, f"false positives on the healthy capture: {[f['check'] for f in fails]}"
    passed = {f["check"] for f in findings if f["status"] == "PASS"}
    assert "dhcp_service_disabled" in passed


def test_baseline_shows_dhcp_actually_worked(real_case):
    assert "DHCP request successful" in real_case["baseline_output"]
    assert "192.168.10.2" in real_case["baseline_output"]


# ------------------------------------------------------------------ pipeline
def test_full_pipeline_runs_on_the_real_case(real_case):
    result = diagnose_case(real_case, provider=MockProvider())
    assert result.ok, result.error
    assert result.diagnosis.evidence_grounded is not False


def test_diagnosis_identifies_the_dhcp_service_fault(real_case):
    result = diagnose_case(real_case, provider=MockProvider())
    root = result.diagnosis.root_cause.lower()
    assert "dhcp" in root and ("disabled" in root or "service" in root)


def test_diagnosis_does_not_blame_the_idle_interfaces(real_case):
    """Fa0/1 and Vlan1 are administratively down in the real capture. They are
    unused ports in their default state, not the fault."""
    result = diagnose_case(real_case, provider=MockProvider())
    root = result.diagnosis.root_cause
    assert "FastEthernet0/1" not in root
    assert "Vlan1" not in root


def test_case_carries_a_complete_fix_and_verification(real_case):
    assert "service dhcp" in real_case["expected_fix"]
    assert "service dhcp" in real_case["verification_command"]
    assert real_case["expected_verification"].strip()


def test_lab_spec_was_generated_for_the_real_case(real_case):
    spec = case_service.lab_spec_path(real_case)
    assert spec is not None and spec.exists()
    body = spec.read_text(encoding="utf-8")
    assert "verified_packet_tracer" in body
    assert "no service dhcp" in body
