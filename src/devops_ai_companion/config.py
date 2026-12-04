from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True, slots=True)
class Settings:
    azure_devops_org_url: str | None
    azure_devops_project: str | None
    azure_devops_pat_configured: bool
    ollama_base_url: str
    ollama_model: str
    log_level: str
    github_repository: str | None = None
    github_token_configured: bool = False
    github_api_url: str = "https://api.github.com"
    ollama_ai_review_enabled: bool = False
    azure_devops_pat: str | None = field(default=None, repr=False)
    github_token: str | None = field(default=None, repr=False)

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            azure_devops_org_url=_optional("AZURE_DEVOPS_ORG_URL"),
            azure_devops_project=_optional("AZURE_DEVOPS_PROJECT"),
            azure_devops_pat_configured=bool(_optional("AZURE_DEVOPS_PAT")),
            github_repository=_optional("GITHUB_REPOSITORY"),
            github_token_configured=bool(_optional("GITHUB_TOKEN")),
            github_token=_optional("GITHUB_TOKEN"),
            github_api_url=os.getenv("GITHUB_API_URL", "https://api.github.com").rstrip("/"),
            azure_devops_pat=_optional("AZURE_DEVOPS_PAT"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen3:8b"),
            ollama_ai_review_enabled=os.getenv("OLLAMA_AI_REVIEW_ENABLED", "false").lower()
            in {"1", "true", "yes", "on"},
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )


def _optional(name: str) -> str | None:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else None
