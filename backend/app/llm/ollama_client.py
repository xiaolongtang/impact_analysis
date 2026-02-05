from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class OllamaResponse:
    content: str
    raw: dict[str, Any]


class OllamaClient:
    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def chat(self, messages: list[dict[str, str]], json_mode: bool = False) -> OllamaResponse:
        url = f"{self.base_url}/v1/chat/completions"
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return OllamaResponse(content=content, raw=data)

    def chat_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        result = self.chat(messages, json_mode=True)
        try:
            return json.loads(result.content)
        except json.JSONDecodeError:
            return {}
