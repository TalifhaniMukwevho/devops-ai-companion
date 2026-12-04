from __future__ import annotations

from typing import Any

from devops_ai_companion import __version__
from devops_ai_companion.config import Settings


def get_status(settings: Settings) -> dict[str, Any]:
    azure_ready = bool(
        settings.azure_devops_org_url
        and settings.azure_devops_project
        and settings.azure_devops_pat_configured
    )

    return {
        "name": "DevOps AI Companion",
        "version": __version__,
        "status": "ready",
        "azure_devops": {
            "configured": azure_ready,
            "organization_url_present": settings.azure_devops_org_url is not None,
            "project_present": settings.azure_devops_project is not None,
            "personal_access_token_configured": settings.azure_devops_pat_configured,
        },
        "github": {
            "configured": bool(settings.github_repository and settings.github_token_configured),
            "repository_present": settings.github_repository is not None,
            "token_configured": settings.github_token_configured,
            "api_url": settings.github_api_url,
        },
        "ollama": {
            "base_url": settings.ollama_base_url,
            "model": settings.ollama_model,
        },
        "log_level": settings.log_level,
    }
