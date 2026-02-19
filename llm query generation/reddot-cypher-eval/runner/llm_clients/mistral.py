"""Mistral 7B Instruct client wrapper."""

from __future__ import annotations

import os

from ._openai_compatible import OpenAICompatibleClient


class MistralClient(OpenAICompatibleClient):
    def __init__(self) -> None:
        base_url = os.getenv("MISTRAL_BASE_URL")
        api_key = os.getenv("MISTRAL_API_KEY")
        model = os.getenv("MISTRAL_MODEL", "mistral-7b-instruct")
        super().__init__(base_url=base_url or "", model=model, api_key=api_key)

