"""
NetSage AI - AI provider abstraction.

    AIProvider (abstract)
     |- OpenAIProvider      OpenAI Chat Completions
     |- AnthropicProvider   Anthropic Messages
     +- MockProvider        offline deterministic heuristic engine

The pipeline only ever talks to `AIProvider.complete()`, so swapping
models -- or running with no network at all -- changes one environment
variable and nothing else.

HONESTY RULES BAKED INTO THIS MODULE
------------------------------------
* No API key is ever read from source. Keys come from the environment
  (see `.env.example`); a missing key raises `ProviderUnavailable` with a
  clear message rather than silently falling back to mock output.
* `MockProvider.is_mock` is True and every artifact it produces is
  labelled MOCK downstream. It is a rule-based baseline, NOT a language
  model, and it is never described as one.
* The mock engine reads only the evidence a real model would see
  (symptom, topology note, show output). It has no access to
  `expected_fault`, so evaluating it measures something real rather than
  replaying the answer key.
"""
from __future__ import annotations

import inspect
import time
from abc import ABC, abstractmethod

from app import config


def _accepted_params(fn) -> set[str]:
    """The keyword arguments an SDK method actually accepts.

    Provider SDKs change their signatures between releases -- `temperature`
    was removed from the Anthropic Messages API in the 1.x line, for example --
    and `requirements.txt` deliberately allows a range of versions. Sending a
    parameter the installed SDK does not know raises a TypeError that looks
    like a NetSage bug when it is really a version mismatch, so every optional
    parameter is filtered against the real signature before the call.
    """
    try:
        return set(inspect.signature(fn).parameters)
    except (TypeError, ValueError):  # C-implemented or wrapped callables
        return set()


def _mentions_parameter(error: Exception, name: str) -> bool:
    """Whether an API error is complaining about one specific parameter."""
    return name in str(error).lower()


class ProviderUnavailable(RuntimeError):
    """The requested provider cannot run (missing SDK, key, or network)."""


class ProviderCallFailed(RuntimeError):
    """The provider was reachable but the call failed."""


class AIProvider(ABC):
    name: str = "abstract"
    is_mock: bool = False

    def __init__(self, model: str | None = None, temperature: float | None = None,
                 timeout: int | None = None) -> None:
        self.unsupported_params = []
        self.model = model or config.DEFAULT_MODELS.get(self.name, "")
        self.temperature = config.TEMPERATURE if temperature is None else temperature
        self.timeout = config.TIMEOUT if timeout is None else timeout

    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str,
                 context: dict | None = None) -> str:
        """Return the raw text of the model's response."""

    #: Parameters this provider wanted to send but the installed SDK or the
    #: model refused. Surfaced to the user rather than silently dropped.
    unsupported_params: list[str]

    def describe(self) -> dict:
        return {"provider": self.name, "model": self.model, "is_mock": self.is_mock,
                "temperature": self.temperature,
                "unsupported_params": list(getattr(self, "unsupported_params", []))}


# ------------------------------------------------------------------ OpenAI
class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        api_key = config.env("OPENAI_API_KEY")
        if not api_key:
            raise ProviderUnavailable(
                "OPENAI_API_KEY is not set. Copy .env.example to .env and add your key, "
                "or run with NETSAGE_PROVIDER=mock for the offline heuristic engine.")
        try:
            from openai import OpenAI  # type: ignore
        except ImportError as exc:
            raise ProviderUnavailable(
                "The `openai` package is not installed. Run: pip install openai") from exc
        base_url = config.env("OPENAI_BASE_URL") or None
        self._client = OpenAI(api_key=api_key, base_url=base_url, timeout=self.timeout)
        self.unsupported_params = []
        self._accepts = _accepted_params(self._client.chat.completions.create)

    def complete(self, system_prompt: str, user_prompt: str,
                 context: dict | None = None) -> str:
        kwargs: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        # Optional parameters, each included only if the installed SDK knows it.
        for key, value in (("temperature", self.temperature),
                           ("response_format", {"type": "json_object"})):
            if not self._accepts or key in self._accepts:
                kwargs[key] = value
            elif key not in self.unsupported_params:
                self.unsupported_params.append(key)

        try:
            resp = self._client.chat.completions.create(**kwargs)
        except Exception as exc:
            # Some models accept a parameter in the signature but reject it at
            # the API (reasoning models refuse a non-default temperature).
            # Retry once without it rather than failing the whole run.
            retried = False
            for key in ("temperature", "response_format"):
                if key in kwargs and _mentions_parameter(exc, key):
                    kwargs.pop(key)
                    if key not in self.unsupported_params:
                        self.unsupported_params.append(key)
                    retried = True
            if not retried:
                raise ProviderCallFailed(f"OpenAI request failed: {exc}") from exc
            try:
                resp = self._client.chat.completions.create(**kwargs)
            except Exception as exc2:
                raise ProviderCallFailed(f"OpenAI request failed: {exc2}") from exc2
        return (resp.choices[0].message.content or "").strip()


# --------------------------------------------------------------- Anthropic
class AnthropicProvider(AIProvider):
    name = "anthropic"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        api_key = config.env("ANTHROPIC_API_KEY")
        if not api_key:
            raise ProviderUnavailable(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key, "
                "or run with NETSAGE_PROVIDER=mock for the offline heuristic engine.")
        try:
            import anthropic  # type: ignore
        except ImportError as exc:
            raise ProviderUnavailable(
                "The `anthropic` package is not installed. Run: pip install anthropic") from exc
        self._client = anthropic.Anthropic(api_key=api_key, timeout=self.timeout)
        self.unsupported_params = []
        self._accepts = _accepted_params(self._client.messages.create)

    def complete(self, system_prompt: str, user_prompt: str,
                 context: dict | None = None) -> str:
        kwargs: dict = {
            "model": self.model,
            "max_tokens": 1500,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        # `temperature` was dropped from the Messages API in the anthropic 1.x
        # SDK. requirements.txt allows >=0.34, so both shapes are in scope and
        # the parameter is sent only when the installed SDK accepts it.
        if not self._accepts or "temperature" in self._accepts:
            kwargs["temperature"] = self.temperature
        elif "temperature" not in self.unsupported_params:
            self.unsupported_params.append("temperature")

        try:
            resp = self._client.messages.create(**kwargs)
        except TypeError as exc:
            # Signature inspection can fail on a wrapped client; fall back to
            # dropping the optional parameter and retrying once.
            if "temperature" in kwargs and _mentions_parameter(exc, "temperature"):
                kwargs.pop("temperature")
                if "temperature" not in self.unsupported_params:
                    self.unsupported_params.append("temperature")
                try:
                    resp = self._client.messages.create(**kwargs)
                except Exception as exc2:
                    raise ProviderCallFailed(
                        f"Anthropic request failed: {exc2}") from exc2
            else:
                raise ProviderCallFailed(f"Anthropic request failed: {exc}") from exc
        except Exception as exc:
            raise ProviderCallFailed(f"Anthropic request failed: {exc}") from exc

        parts = [block.text for block in resp.content
                 if getattr(block, "type", "") == "text"]
        return "\n".join(parts).strip()


# -------------------------------------------------------------------- Mock
class MockProvider(AIProvider):
    """Offline deterministic heuristic engine.

    This is NOT a language model. It is a small rule-and-keyword engine
    that reads the same evidence a model would and emits the same JSON
    schema, so the whole pipeline (validation, review, evaluation,
    dashboard) can be exercised and tested without network access or an
    API key. Everything it produces is labelled MOCK.
    """
    name = "mock"
    is_mock = True

    def complete(self, system_prompt: str, user_prompt: str,
                 context: dict | None = None) -> str:
        from app.ai.mock_engine import diagnose_offline
        time.sleep(0)  # keeps the call shape identical to a network provider
        return diagnose_offline(context or {})


# ------------------------------------------------------------------ factory
_PROVIDERS: dict[str, type[AIProvider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "mock": MockProvider,
}


def available_providers() -> list[str]:
    return sorted(_PROVIDERS)


def get_provider(name: str | None = None, model: str | None = None,
                 **kwargs) -> AIProvider:
    """Instantiate a provider by name (defaults to NETSAGE_PROVIDER)."""
    key = (name or config.PROVIDER).strip().lower()
    if key not in _PROVIDERS:
        raise ProviderUnavailable(
            f"Unknown provider {key!r}. Available: {', '.join(available_providers())}.")
    chosen_model = model or config.MODEL or config.DEFAULT_MODELS.get(key)
    return _PROVIDERS[key](model=chosen_model, **kwargs)
