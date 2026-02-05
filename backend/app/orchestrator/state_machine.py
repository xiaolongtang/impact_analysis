from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Step(str, Enum):
    ASK_FIELD_NAME = "ASK_FIELD_NAME"
    ASK_MODEL_ID = "ASK_MODEL_ID"
    DONE = "DONE"


@dataclass
class ConversationState:
    conversation_id: str
    intent_id: str
    step: Step
    lang: str = "zh"
    slots: dict[str, Any] = field(default_factory=dict)
    last_candidates: list[dict[str, Any]] = field(default_factory=list)
