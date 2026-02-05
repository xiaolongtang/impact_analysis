from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from app.config import settings
from app.i18n import normalize_lang, t
from app.llm.ollama_client import OllamaClient
from app.llm.prompts import ROUTER_SYSTEM_PROMPT
from app.neo4j.repositories import Neo4jRepository
from app.orchestrator.registry import IntentRegistry
from app.orchestrator.state_machine import ConversationState, Step
from app.services.graph_render import render_svg
from app.services.impact_analysis import summarize_graph
from app.templates.xmd import render_field_name_input, render_model_select, render_result


@dataclass
class ChatResponse:
    conversation_id: str
    message: str


class Orchestrator:
    def __init__(self, registry: IntentRegistry, repository: Neo4jRepository, llm: OllamaClient | None) -> None:
        self.registry = registry
        self.repository = repository
        self.llm = llm
        self._states: dict[str, ConversationState] = {}
        self._graph_svgs: dict[str, str] = {}
        self._graph_json: dict[str, dict[str, Any]] = {}

    def get_graph_svg(self, conversation_id: str) -> str | None:
        return self._graph_svgs.get(conversation_id)

    def get_graph_json(self, conversation_id: str) -> dict[str, Any] | None:
        return self._graph_json.get(conversation_id)

    def handle_user_message(self, conversation_id: str | None, content: str, lang: str | None = None) -> ChatResponse:
        conv_id = conversation_id or str(uuid.uuid4())
        conv_lang = normalize_lang(lang)
        intent_id = self._route_intent(content)
        if intent_id != "impact_analysis_data_model":
            return ChatResponse(conversation_id=conv_id, message=t(conv_lang, "error.unsupported_intent"))

        state = ConversationState(
            conversation_id=conv_id,
            intent_id=intent_id,
            step=Step.ASK_FIELD_NAME,
            lang=conv_lang,
        )
        self._states[conv_id] = state
        return ChatResponse(conversation_id=conv_id, message=render_field_name_input(conv_lang))

    def handle_ui_submit(self, conversation_id: str, key: str, value: str, lang: str | None = None) -> ChatResponse:
        state = self._states.get(conversation_id)
        if state is None:
            return ChatResponse(conversation_id=conversation_id, message=t(lang, "error.session_expired"))

        if lang:
            state.lang = normalize_lang(lang)
        conv_lang = state.lang

        if key == "field_name":
            state.slots["field_name"] = value
            candidates = self.repository.get_candidates_by_field_name(value, settings.MAX_CANDIDATES)
            candidate_dicts = [c.__dict__ for c in candidates]
            state.last_candidates = candidate_dicts
            state.step = Step.ASK_MODEL_ID
            if not candidate_dicts:
                return ChatResponse(
                    conversation_id=conversation_id,
                    message=t(conv_lang, "error.no_candidates"),
                )
            return ChatResponse(conversation_id=conversation_id, message=render_model_select(candidate_dicts, conv_lang))

        if key == "model_id":
            if not state.last_candidates:
                return ChatResponse(conversation_id=conversation_id, message=t(conv_lang, "error.candidates_empty"))
            allowed_ids = {item["model_id"] for item in state.last_candidates}
            if value not in allowed_ids:
                return ChatResponse(
                    conversation_id=conversation_id,
                    message=t(conv_lang, "error.invalid_selection"),
                )

            state.slots["model_id"] = value
            state.step = Step.DONE

            graph = self.repository.get_downstream_graph(value, settings.MAX_DEPTH)
            svg = render_svg(graph, conv_lang)
            self._graph_svgs[conversation_id] = svg
            self._graph_json[conversation_id] = self.repository.get_downstream_graph_json(value, settings.MAX_DEPTH)

            summary = summarize_graph(graph, self.llm, conv_lang)
            table_rows = [node.__dict__ for node in graph.nodes if node.model_id != graph.start_model_id][:20]
            message = render_result(conversation_id, table_rows, summary.markdown, settings.MAX_DEPTH, conv_lang)
            return ChatResponse(conversation_id=conversation_id, message=message)

        return ChatResponse(conversation_id=conversation_id, message=t(conv_lang, "error.unknown_submit"))

    def _route_intent(self, content: str) -> str:
        content_lower = content.lower()
        intent = self._match_phrases(content_lower)

        if intent or not self.llm or not settings.ENABLE_LLM_ROUTER:
            return intent or "unknown"

        try:
            result = self.llm.chat_json(
                [
                    {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
                    {"role": "user", "content": content},
                ]
            )
            return result.get("intent", "unknown")
        except Exception:
            return "unknown"

    def _match_phrases(self, content_lower: str) -> str | None:
        for intent in self.registry.all_intents():
            for phrase in intent.match_phrases:
                if phrase in content_lower:
                    return intent.id
        return None
