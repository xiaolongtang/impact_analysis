from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class IntentDefinition:
    id: str
    match_phrases: list[str]
    raw: dict[str, Any]


class IntentRegistry:
    def __init__(self, registry_path: Path) -> None:
        self.registry_path = registry_path
        self._intents: dict[str, IntentDefinition] = {}
        self._load()

    def _load(self) -> None:
        data = yaml.safe_load(self.registry_path.read_text(encoding="utf-8"))
        intents = data.get("intents", []) if isinstance(data, dict) else []
        for intent in intents:
            intent_id = intent.get("id")
            match_phrases = intent.get("match_phrases", [])
            if intent_id:
                self._intents[intent_id] = IntentDefinition(
                    id=intent_id,
                    match_phrases=[phrase.lower() for phrase in match_phrases],
                    raw=intent,
                )

    def all_intents(self) -> list[IntentDefinition]:
        return list(self._intents.values())

    def get(self, intent_id: str) -> IntentDefinition | None:
        return self._intents.get(intent_id)
