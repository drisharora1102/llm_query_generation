"""OpenAI-compatible HTTP client used by local/open model backends."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests


class OpenAICompatibleClient:
    def __init__(self, base_url: str, model: str, api_key: Optional[str] = None, timeout_s: int = 60) -> None:
        if not base_url:
            raise ValueError("base_url is required for OpenAI-compatible clients")
        if not model:
            raise ValueError("model is required for OpenAI-compatible clients")

        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s

    def generate(self, prompt: str) -> Dict[str, Any]:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        started = time.perf_counter()
        response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_s)
        response.raise_for_status()
        latency_ms = int((time.perf_counter() - started) * 1000)

        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError(f"No choices in OpenAI-compatible response: {data}")

        message = choices[0].get("message", {})
        text = (message.get("content") or "").strip()
        if not text:
            raise RuntimeError(f"Empty completion content: {data}")

        return {"text": text, "latency_ms": latency_ms}

