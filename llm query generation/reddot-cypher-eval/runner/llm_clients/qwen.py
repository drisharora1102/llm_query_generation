"""Qwen2.5 7B Instruct client wrapper."""

from __future__ import annotations

import os

from ._openai_compatible import OpenAICompatibleClient


class QwenClient(OpenAICompatibleClient):
    def __init__(self) -> None:
        base_url = os.getenv("QWEN_BASE_URL")
        api_key = os.getenv("QWEN_API_KEY")
        model = os.getenv("QWEN_MODEL", "Qwen2.5-7B-Instruct")
        super().__init__(base_url=base_url or "", model=model, api_key=api_key)
