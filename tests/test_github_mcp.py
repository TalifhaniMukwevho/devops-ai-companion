from devops_ai_companion import server
from devops_ai_companion.config import Settings


class FakeGitHubClient:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def get_pull_request(self, pull_request_number):
        return {
            "number": pull_request_number,
            "title": "Add debug output",
            "head": {
                "sha": "immutable-head-sha",
                "repo": {"full_name": "contributor/demo-repo"},
            },
        }

    def get_pull_request_files(self, pull_request_number):
        return [
            {"filename": "src/app.py", "status": "modified"},
            {"filename": "deleted.py", "status": "removed"},
        ]

    def get_file_content(self, path, ref, *, repository):
        assert path == "src/app.py"
        assert ref == "immutable-head-sha"
        assert repository == "contributor/demo-repo"
        return 'print("debug")\n'


class FakeOllamaClient:
    model = "qwen3:1.7b"

    def __init__(self, base_url, model, *, timeout=30.0):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def generate(self, prompt, *, system=None, format=None):
        return {
            "response": '{"findings": [{"line": 1, "severity": "high", "recommendation": "Review the unsafe operation."}]}'
        }


def test_github_mcp_review_uses_shared_analyzer_and_does_not_post(monkeypatch):
    monkeypatch.setattr(server, "_github_client", lambda settings, repository=None: FakeGitHubClient())

    report = server.github_review_pull_request(17, "octo-org/demo-repo")

    assert report["pull_request"]["number"] == 17
    assert report["pull_request"]["head_sha"] == "immutable-head-sha"
    assert report["summary"]["medium"] == 1
    assert report["review_status"] == "failed"
    assert report["findings"][0]["path"] == "src/app.py"
    assert "deleted.py" not in report["skipped_files"]


def test_github_mcp_review_uses_ollama_when_enabled(monkeypatch):
    settings = Settings(
        azure_devops_org_url=None,
        azure_devops_project=None,
        azure_devops_pat_configured=False,
        ollama_base_url="http://localhost:11434",
        ollama_model="qwen3:1.7b",
        log_level="INFO",
        github_repository="octo-org/demo-repo",
        github_token_configured=True,
        github_token="test-token",
        ollama_ai_review_enabled=True,
    )
    monkeypatch.setattr(
        server.Settings,
        "from_environment",
        classmethod(lambda cls: settings),
    )
    monkeypatch.setattr(server, "_github_client", lambda settings, repository=None: FakeGitHubClient())
    monkeypatch.setattr(server, "OllamaClient", FakeOllamaClient)

    report = server.github_review_pull_request(17)

    assert report["analysis"]["engine"] == "ollama"
    assert report["analysis"]["model"] == "qwen3:1.7b"
    assert any(finding["category"] == "ai-code-review" for finding in report["findings"])
