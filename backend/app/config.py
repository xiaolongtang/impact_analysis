import os

from dotenv import load_dotenv


load_dotenv()


def _get_env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    if value is None or value == "":
        return default
    return value


class Settings:
    NEO4J_URI: str = _get_env("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = _get_env("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = _get_env("NEO4J_PASSWORD", "password")
    OLLAMA_BASE_URL: str | None = _get_env("OLLAMA_BASE_URL")
    OLLAMA_MODEL: str | None = _get_env("OLLAMA_MODEL", "qwen2.5:latest")
    MAX_DEPTH: int = int(_get_env("MAX_DEPTH", "4"))
    MAX_CANDIDATES: int = int(_get_env("MAX_CANDIDATES", "50"))
    ENABLE_LLM_ROUTER: bool = _get_env("ENABLE_LLM_ROUTER", "true").lower() == "true"


settings = Settings()
