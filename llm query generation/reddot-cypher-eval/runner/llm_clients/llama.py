"""Llama 3.1 8B Instruct client wrapper."""

from __future__ import annotations

import os

from ._openai_compatible import OpenAICompatibleClient


class LlamaClient(OpenAICompatibleClient):
    def __init__(self) -> None:
        base_url = os.getenv("LLAMA_BASE_URL")
        api_key = os.getenv("LLAMA_API_KEY")
        model = os.getenv("LLAMA_MODEL", "meta-llama/llama-3.1-8b-instruct")
        super().__init__(base_url=base_url or "", model=model, api_key=api_key)

