#!/usr/bin/env python3
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional

DEFAULT_BASE_URL = "http://127.0.0.1:18000"
DEFAULT_MODEL = "lawllm-7b"
DEFAULT_SYSTEM_PROMPT = "你是LawLLM，一个由复旦大学DISC实验室创造的法律助手。"


class LawLLMError(Exception):
    """Base error for LawLLM API client."""


class ServiceConnectionError(LawLLMError):
    """Raised when service cannot be reached."""


class ServiceHTTPError(LawLLMError):
    """Raised when service returns non-2xx response."""


class ServiceResponseError(LawLLMError):
    """Raised when response payload is malformed."""


@dataclass
class AskOnceResult:
    answer: str
    model: str
    latency_ms: int
    raw_response: Dict[str, Any]


class LawLLMClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("LAWLLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.model = model or os.getenv("LAWLLM_MODEL") or DEFAULT_MODEL
        self.api_key = api_key or os.getenv("LAWLLM_API_KEY") or "dummy"
        self.timeout = float(timeout or os.getenv("LAWLLM_TIMEOUT") or 120)

    def _request_json(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url=url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method=method,
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")
            except Exception:
                pass
            raise ServiceHTTPError(f"HTTP {e.code} {e.reason}. {detail}".strip()) from e
        except urllib.error.URLError as e:
            raise ServiceConnectionError(f"Cannot connect to {url}: {e}") from e
        except TimeoutError as e:
            raise ServiceConnectionError(f"Request timed out for {url}") from e
        except json.JSONDecodeError as e:
            raise ServiceResponseError(f"Invalid JSON response from {url}: {e}") from e

    def health_check(self) -> Dict[str, Any]:
        data = self._request_json("GET", "/v1/models")
        models = data.get("data")
        if not isinstance(models, list):
            raise ServiceResponseError("/v1/models response missing list field 'data'")
        matched = any((m or {}).get("id") == self.model for m in models)
        return {
            "ok": matched,
            "model": self.model,
            "base_url": self.base_url,
            "models": [m.get("id") for m in models if isinstance(m, dict)],
        }

    def ask_once(
        self,
        prompt: str,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        max_tokens: int = 256,
        temperature: float = 0.2,
    ) -> AskOnceResult:
        prompt = (prompt or "").strip()
        if not prompt:
            raise ValueError("prompt cannot be empty")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
        }

        start = time.perf_counter()
        data = self._request_json("POST", "/v1/chat/completions", payload)
        latency_ms = int((time.perf_counter() - start) * 1000)

        try:
            answer = data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            raise ServiceResponseError(f"Unexpected chat response payload: {json.dumps(data, ensure_ascii=False)}") from e

        if not answer:
            raise ServiceResponseError("Model returned empty answer")

        return AskOnceResult(
            answer=answer,
            model=self.model,
            latency_ms=latency_ms,
            raw_response=data,
        )
