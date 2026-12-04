from devops_ai_companion.config import Settings
from devops_ai_companion.status import get_status


def test_status_reports_unconfigured_azure_devops_without_secrets():
    settings = Settings(
        azure_devops_org_url=None,
        azure_devops_project=None,
        azure_devops_pat_configured=False,
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen3:8b",
        log_level="INFO",
    )

    result = get_status(settings)

    assert result["status"] == "ready"
    assert result["azure_devops"] == {
        "configured": False,
        "organization_url_present": False,
        "project_present": False,
        "personal_access_token_configured": False,
    }
    assert "not-a-real-secret" not in str(result)


def test_settings_repr_does_not_expose_pat():
    settings = Settings(
        azure_devops_org_url="https://dev.azure.com/example",
        azure_devops_project="ExampleProject",
        azure_devops_pat_configured=True,
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen3:8b",
        log_level="INFO",
        azure_devops_pat="do-not-print-this-secret",
    )

    assert "do-not-print-this-secret" not in repr(settings)


def test_settings_repr_does_not_expose_github_token():
    settings = Settings(
        azure_devops_org_url=None,
        azure_devops_project=None,
        azure_devops_pat_configured=False,
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen3:8b",
        log_level="INFO",
        github_repository="octo-org/demo-repo",
        github_token_configured=True,
        github_token="ghp-do-not-print-this-token",
    )

    assert "ghp-do-not-print-this-token" not in repr(settings)


def test_status_reports_github_setup_without_token_value():
    settings = Settings(
        azure_devops_org_url=None,
        azure_devops_project=None,
        azure_devops_pat_configured=False,
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen3:8b",
        log_level="INFO",
        github_repository="octo-org/demo-repo",
        github_token_configured=True,
        github_token="ghp-never-return-this-token",
    )

    result = get_status(settings)

    assert result["github"]["configured"] is True
    assert result["github"]["repository_present"] is True
    assert "ghp-never-return-this-token" not in str(result)


def test_settings_enable_local_ai_review_from_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_AI_REVIEW_ENABLED", "true")

    assert Settings.from_environment().ollama_ai_review_enabled is True


def test_status_reports_fully_configured_azure_devops():
    settings = Settings(
        azure_devops_org_url="https://dev.azure.com/example",
        azure_devops_project="ExampleProject",
        azure_devops_pat_configured=True,
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen3:8b",
        log_level="DEBUG",
    )

    result = get_status(settings)

    assert result["azure_devops"]["configured"] is True
    assert result["log_level"] == "DEBUG"
