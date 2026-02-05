from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from neomodel import config as neo4j_config
from pydantic import BaseModel

from app.config import settings
from app.llm.ollama_client import OllamaClient
from app.neo4j.repositories import Neo4jRepository
from app.orchestrator.handlers import Orchestrator
from app.orchestrator.registry import IntentRegistry


class ChatEvent(BaseModel):
    conversation_id: str | None = None
    type: Literal["user_message", "ui_submit"]
    content: str | None = None
    key: str | None = None
    value: str | None = None
    lang: Literal["zh", "en"] | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    message: str


def _build_database_url() -> str:
    uri = settings.NEO4J_URI.replace("bolt://", "")
    return f"bolt://{settings.NEO4J_USER}:{settings.NEO4J_PASSWORD}@{uri}"


neo4j_config.DATABASE_URL = _build_database_url()

registry_path = Path(__file__).resolve().parent / "orchestrator" / "intent_registry.yaml"
registry = IntentRegistry(registry_path)
repository = Neo4jRepository()
llm_client = None
if settings.OLLAMA_BASE_URL and settings.OLLAMA_MODEL:
    llm_client = OllamaClient(settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL)

orchestrator = Orchestrator(registry, repository, llm_client)

app = FastAPI(title="Data Model Impact Analysis")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/chat/events", response_model=ChatResponse)
def chat_events(event: ChatEvent) -> ChatResponse:
    if event.type == "user_message":
        if not event.content:
            raise HTTPException(status_code=400, detail="content is required")
        result = orchestrator.handle_user_message(event.conversation_id, event.content, event.lang)
        return ChatResponse(**result.__dict__)

    if event.type == "ui_submit":
        if not event.conversation_id or not event.key or event.value is None:
            raise HTTPException(status_code=400, detail="conversation_id, key, value are required")
        result = orchestrator.handle_ui_submit(event.conversation_id, event.key, event.value, event.lang)
        return ChatResponse(**result.__dict__)

    raise HTTPException(status_code=400, detail="invalid event type")


@app.get("/api/impact-analysis/{conversation_id}/graph.svg")
def get_graph_svg(conversation_id: str) -> Response:
    svg = orchestrator.get_graph_svg(conversation_id)
    if not svg:
        raise HTTPException(status_code=404, detail="graph not found")
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/api/impact-analysis/{conversation_id}/graph.json")
def get_graph_json(conversation_id: str) -> dict:
    graph = orchestrator.get_graph_json(conversation_id)
    if not graph:
        raise HTTPException(status_code=404, detail="graph not found")
    return graph
