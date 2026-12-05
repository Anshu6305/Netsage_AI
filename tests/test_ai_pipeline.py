"""AI schema handling, provider abstraction and pipeline error paths."""
import json

import pytest

from app.ai.pipeline import diagnose_case
from app.ai.providers import (AIProvider, MockProvider, ProviderCallFailed,
                              ProviderUnavailable, get_provider)
from app.ai.schema import (NOT_PROVIDED, DiagnosisError, check_evidence_grounding,
                           extract_json, validate)

GOOD = {
    "case_id": "C001", "root_cause": "VLAN 20 missing from the database",
    "osi_layer": "Layer 2", "confidence": "high",
    "evidence": "Access Mode VLAN: 20 (Inactive)",
    "next_command": "show vlan brief", "fix_steps": ["vlan 20", "verify"],
}


# ------------------------------------------------------------ JSON shapes
def test_valid_response_parses():
    d = validate(extract_json(json.dumps(GOOD)), "C001")
    assert d.root_cause.startswith("VLAN 20") and not d.warnings


def test_json_inside_prose_and_fences_is_recovered():
    text = "Sure! Here is my analysis:\n```json\n" + json.dumps(GOOD) + "\n```\nHope that helps."
    assert validate(extract_json(text), "C001").confidence == "high"


def test_malformed_json_raises_a_clear_error():
    with pytest.raises(DiagnosisError, match="No valid JSON object"):
        extract_json("I think the VLAN is missing but I'm not returning JSON.")


def test_empty_response_raises():
    with pytest.raises(DiagnosisError, match="empty response"):
        extract_json("   ")


def test_missing_fields_become_warnings_not_invented_values():
    d = validate({"root_cause": "something"}, "C009")
    assert d.evidence == NOT_PROVIDED
    assert d.fix_steps == []
    assert any("evidence" in w for w in d.warnings)
    assert any("fix_steps" in w for w in d.warnings)


def test_unknown_confidence_defaults_to_low_so_a_human_looks():
    d = validate(dict(GOOD, confidence="pretty sure"), "C001")
    assert d.confidence == "low"
    assert any("not one of low/medium/high" in w for w in d.warnings)


def test_numeric_confidence_is_mapped_to_a_band():
    assert validate(dict(GOOD, confidence="0.9"), "C001").confidence == "high"
    assert validate(dict(GOOD, confidence="20%"), "C001").confidence == "low"


def test_fix_steps_as_a_string_is_repaired():
    d = validate(dict(GOOD, fix_steps="step one\nstep two"), "C001")
    assert d.fix_steps == ["step one", "step two"]


def test_case_id_mismatch_is_flagged():
    d = validate(dict(GOOD, case_id="C999"), "C001")
    assert d.case_id == "C001"
    assert any("case_id" in w for w in d.warnings)


def test_osi_layer_vocabulary_is_normalised():
    assert validate(dict(GOOD, osi_layer="l3"), "C1").osi_layer == "Layer 3"
    assert validate(dict(GOOD, osi_layer="3/4"), "C1").osi_layer == "Layer 3/4"


# ------------------------------------------------------ evidence grounding
def test_ungrounded_evidence_is_flagged():
    d = validate(dict(GOOD, evidence="OSPF neighbour stuck in EXSTART on Serial0/0/0"),
                 "C001")
    d = check_evidence_grounding(d, "SW1# show vlan brief\n1 default active")
    assert d.evidence_grounded is False
    assert any("low overlap" in w for w in d.warnings)


def test_grounded_evidence_passes():
    d = check_evidence_grounding(validate(GOOD, "C001"),
                                 "SW1# show interfaces fa0/5 switchport\n"
                                 "Access Mode VLAN: 20 (Inactive)")
    assert d.evidence_grounded is True


# ------------------------------------------------------------- providers
def test_mock_provider_is_labelled_as_mock():
    p = get_provider("mock")
    assert p.is_mock and p.name == "mock"


def test_unknown_provider_is_rejected():
    with pytest.raises(ProviderUnavailable, match="Unknown provider"):
        get_provider("definitely-not-a-provider")


def test_missing_api_key_raises_rather_than_falling_back(monkeypatch):
    monkeypatch.setattr("app.config.env", lambda name, default="": "")
    with pytest.raises(ProviderUnavailable, match="OPENAI_API_KEY"):
        get_provider("openai")


def test_mock_engine_never_sees_the_answer_key(case_index):
    """The offline engine must diagnose from evidence, not from expected_fault."""
    case = dict(case_index["C001"])
    case["expected_fault"] = "ZZZ SENTINEL ANSWER KEY ZZZ"
    result = diagnose_case(case, provider=MockProvider())
    assert "SENTINEL" not in result.diagnosis.root_cause
    assert "SENTINEL" not in result.diagnosis.evidence


# ------------------------------------------------------- pipeline failures
class _BrokenProvider(AIProvider):
    name, is_mock = "broken", False

    def complete(self, system_prompt, user_prompt, context=None):
        raise ProviderCallFailed("simulated API outage")


class _GarbageProvider(AIProvider):
    name, is_mock = "garbage", False

    def complete(self, system_prompt, user_prompt, context=None):
        return "the network is broken, trust me"


def test_api_unavailable_is_reported_not_masked(case_index):
    res = diagnose_case(case_index["C001"], provider=_BrokenProvider())
    assert not res.ok
    assert res.error_type == "ProviderCallFailed"
    assert "simulated API outage" in res.error
    # the deterministic checks still ran and are still available to the reviewer
    assert res.rule_findings


def test_unparseable_model_output_is_reported(case_index):
    res = diagnose_case(case_index["C001"], provider=_GarbageProvider())
    assert not res.ok and res.error_type == "DiagnosisError"


def test_insufficient_evidence_yields_low_confidence():
    res = diagnose_case({"case_id": "EMPTY", "symptom": "internet is slow",
                         "topology_note": "", "show_output": "(nothing captured)"},
                        provider=MockProvider())
    assert res.ok and res.diagnosis.confidence == "low"
    assert "insufficient evidence" in res.diagnosis.root_cause.lower()


def test_pipeline_runs_every_case_without_error(cases):
    provider = MockProvider()
    bad = [c["case_id"] for c in cases
           if not diagnose_case(c, provider=provider).ok]
    assert not bad, f"pipeline failed on: {bad}"


def test_diagnosis_carries_provenance(case_index):
    res = diagnose_case(case_index["C001"], provider=MockProvider())
    assert res.diagnosis.is_mock is True
    assert "MOCK" in res.diagnosis.provenance_label


# ===================================================================
# Live-provider SDK compatibility.
#
# requirements.txt allows a range of SDK versions, and provider SDKs change
# their signatures between releases: `temperature` was removed from the
# Anthropic Messages API in the 1.x line. Sending a parameter the installed
# SDK does not accept raises a TypeError *before any request is made*, which
# looks like a NetSage bug but is really a version mismatch. These tests pin
# the tolerance down.
# ===================================================================
import importlib.util  # noqa: E402

from app.ai.providers import _accepted_params, _mentions_parameter  # noqa: E402

HAS_ANTHROPIC = importlib.util.find_spec("anthropic") is not None
HAS_OPENAI = importlib.util.find_spec("openai") is not None


def test_accepted_params_reads_a_real_signature():
    def sample(a, b=1, *, c=2):
        return a, b, c
    assert {"a", "b", "c"} <= _accepted_params(sample)


def test_accepted_params_is_safe_on_uninspectable_callables():
    assert _accepted_params(len) == set() or "obj" in _accepted_params(len)


def test_mentions_parameter_is_case_insensitive():
    assert _mentions_parameter(Exception("Unexpected keyword argument 'Temperature'"),
                               "temperature")
    assert not _mentions_parameter(Exception("Unauthorized"), "temperature")


class _FakeMessages:
    """An SDK whose create() refuses `temperature`, like anthropic 1.x."""
    def __init__(self):
        self.calls = []

    def create(self, *, model, max_tokens, system, messages, **kw):
        self.calls.append(kw)
        if "temperature" in kw:
            raise TypeError("Messages.create() got an unexpected keyword "
                            "argument 'temperature'")
        return type("R", (), {"content": [type("B", (), {"type": "text",
                                                         "text": '{"ok": true}'})()]})()


@pytest.mark.skipif(not HAS_ANTHROPIC, reason="anthropic SDK not installed")
def test_anthropic_provider_drops_temperature_when_the_sdk_rejects_it(monkeypatch):
    from app.ai.providers import AnthropicProvider
    monkeypatch.setattr("app.config.env",
                        lambda name, default="": "test-key" if "ANTHROPIC" in name else "")
    provider = AnthropicProvider()
    fake = _FakeMessages()
    provider._client = type("C", (), {"messages": fake})()
    provider._accepts = set()  # force the runtime-retry path

    out = provider.complete("system", "user", {})
    assert out == '{"ok": true}'
    assert "temperature" in provider.unsupported_params
    assert len(fake.calls) == 2, "should retry exactly once without the parameter"
    assert "temperature" not in fake.calls[-1]


@pytest.mark.skipif(not HAS_ANTHROPIC, reason="anthropic SDK not installed")
def test_anthropic_provider_filters_by_signature_before_calling(monkeypatch):
    """The preferred path: never send the parameter at all."""
    from app.ai.providers import AnthropicProvider
    monkeypatch.setattr("app.config.env",
                        lambda name, default="": "test-key" if "ANTHROPIC" in name else "")
    provider = AnthropicProvider()
    fake = _FakeMessages()
    provider._client = type("C", (), {"messages": fake})()
    provider._accepts = {"model", "max_tokens", "system", "messages"}

    provider.complete("system", "user", {})
    assert len(fake.calls) == 1, "should not have needed a retry"
    assert "temperature" not in fake.calls[0]
    assert "temperature" in provider.unsupported_params


@pytest.mark.skipif(not HAS_ANTHROPIC, reason="anthropic SDK not installed")
def test_anthropic_client_is_the_real_sdk(monkeypatch):
    """Guards against the live path quietly becoming a stub."""
    import anthropic
    from app.ai.providers import AnthropicProvider
    monkeypatch.setattr("app.config.env",
                        lambda name, default="": "test-key" if "ANTHROPIC" in name else "")
    assert isinstance(AnthropicProvider()._client, anthropic.Anthropic)


@pytest.mark.skipif(not HAS_OPENAI, reason="openai SDK not installed")
def test_openai_client_is_the_real_sdk(monkeypatch):
    import openai
    from app.ai.providers import OpenAIProvider
    monkeypatch.setattr("app.config.env",
                        lambda name, default="": "test-key" if "OPENAI" in name else "")
    assert isinstance(OpenAIProvider()._client, openai.OpenAI)


@pytest.mark.skipif(not HAS_OPENAI, reason="openai SDK not installed")
def test_openai_provider_retries_without_a_rejected_parameter(monkeypatch):
    """Reasoning models accept `temperature` in the signature and reject it at
    the API. One retry without it beats failing the whole run."""
    from app.ai.providers import OpenAIProvider
    monkeypatch.setattr("app.config.env",
                        lambda name, default="": "test-key" if "OPENAI" in name else "")
    provider = OpenAIProvider()

    calls = []

    def create(**kw):
        calls.append(kw)
        if "temperature" in kw:
            raise ValueError("Unsupported value: 'temperature' is not supported "
                             "with this model")
        return type("R", (), {"choices": [type("C", (), {"message": type(
            "M", (), {"content": '{"ok": true}'})()})()]})()

    provider._client = type("C", (), {
        "chat": type("Ch", (), {"completions": type("Co", (), {"create": staticmethod(create)})()})()
    })()
    provider._accepts = set()

    assert provider.complete("system", "user", {}) == '{"ok": true}'
    assert "temperature" in provider.unsupported_params
    assert len(calls) == 2 and "temperature" not in calls[-1]


def test_providers_report_dropped_parameters_in_describe():
    """Anything silently dropped must still be visible to the operator."""
    from app.ai.providers import MockProvider
    p = MockProvider()
    assert "unsupported_params" in p.describe()
    assert p.describe()["unsupported_params"] == []
