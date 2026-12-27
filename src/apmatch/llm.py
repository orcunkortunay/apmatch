"""Thin wrapper around the Anthropic SDK: credentials, error handling and usage counting in one place."""

from __future__ import annotations

import json
import threading
from collections import Counter
from collections.abc import Callable
from typing import Any, TypeVar

import anthropic
from pydantic import BaseModel, ValidationError

from .config import LLMConfig

T = TypeVar("T", bound=BaseModel)

# If a safety classifier declines a harmless invoice (e.g. from a chemicals supplier), the API retries the
# same request on a fallback model instead of failing.
FALLBACK = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}


def fallback(model: str) -> dict[str, Any]:
    """Haiku has no fallback model. A declined invoice then goes to a person."""
    return {} if model.startswith("claude-haiku") else FALLBACK


class LLMError(Exception):
    pass


class LLM:
    def __init__(self, config: LLMConfig, client: anthropic.Anthropic | None = None) -> None:
        self.config = config
        self.client = client or anthropic.Anthropic(timeout=180)
        self._local = threading.local()  # one invoice is processed in one thread

    def _count(self, usage: Any) -> None:
        cached = (usage.cache_creation_input_tokens or 0) + (usage.cache_read_input_tokens or 0)
        counter = self._local.__dict__.setdefault("used", Counter())
        counter.update(requests=1, input_tokens=usage.input_tokens + cached, output_tokens=usage.output_tokens)

    def take_usage(self) -> dict[str, int]:
        """What was used in this thread since the last call."""
        return dict(self._local.__dict__.pop("used", {}))

    @classmethod
    def available(cls, config: LLMConfig) -> LLM | None:
        """The configured LLM, or None when it is off or no credentials exist (mode 'auto')."""
        if config.mode == "off":
            return None
        try:
            client = anthropic.Anthropic(timeout=180)
            has_credentials = bool(
                client.api_key or client.auth_token or getattr(client, "credentials", None)
            )
        except anthropic.AnthropicError:
            has_credentials = False
        if has_credentials:
            return cls(config, client)
        if config.mode == "required":
            raise LLMError("llm.mode is 'required', but no Anthropic credentials were found")
        return None

    def parse(self, schema: type[T], system: str, content: list[dict[str, Any]], effort: str) -> T:
        """One request, one validated object."""

        def call() -> T:
            response = self.client.beta.messages.parse(
                model=self.config.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": content}],
                output_format=schema,
                output_config={"effort": effort},
                **fallback(self.config.model),
            )
            self._count(response.usage)
            return self._result(response)

        return self._guard(call)

    def run_tools(
        self, schema: type[T], system: str, prompt: str, tools: list[Any], effort: str
    ) -> tuple[T, list[dict[str, Any]], dict[str, int]]:
        """Agent loop: the model calls read-only tools until it can fill in `schema`."""

        def call() -> tuple[T, list[dict[str, Any]], dict[str, int]]:
            runner = self.client.beta.messages.tool_runner(
                model=self.config.model,
                max_tokens=16000,
                max_iterations=self.config.max_steps,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                tools=tools,
                output_format=schema,
                output_config={"effort": effort},
                thread=False,  # keep no conversation on the server, and let fallbacks apply
                **fallback(self.config.model),
            )
            calls, usage, last = [], {"input_tokens": 0, "output_tokens": 0}, None
            for last in runner:
                self._count(last.usage)
                usage["input_tokens"] += last.usage.input_tokens
                usage["output_tokens"] += last.usage.output_tokens
                calls += [{"tool": b.name, "input": b.input} for b in last.content if b.type == "tool_use"]
            return self._result(last), calls, usage

        return self._guard(call)

    @staticmethod
    def _result(response: Any) -> Any:
        if response is None or response.stop_reason != "end_turn":
            raise LLMError(f"no usable answer (stopped: {response and response.stop_reason})")
        if response.parsed_output is None:
            raise LLMError("the answer was empty")
        return response.parsed_output

    @staticmethod
    def _guard(call: Callable[[], Any]) -> Any:
        try:
            return call()
        except anthropic.AuthenticationError as exc:
            raise LLMError("the API credentials were rejected") from exc
        except anthropic.RateLimitError as exc:
            raise LLMError("rate limit reached") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"API error {exc.status_code}: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError("the API could not be reached") from exc
        except (ValidationError, json.JSONDecodeError) as exc:
            raise LLMError("the answer did not match the expected format") from exc
