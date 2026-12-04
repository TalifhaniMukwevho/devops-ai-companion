from devops_ai_companion import server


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


def test_github_mcp_review_uses_shared_analyzer_and_does_not_post(monkeypatch):
    monkeypatch.setattr(server, "_github_client", lambda settings, repository=None: FakeGitHubClient())

    report = server.github_review_pull_request(17, "octo-org/demo-repo")

    assert report["pull_request"]["number"] == 17
    assert report["pull_request"]["head_sha"] == "immutable-head-sha"
    assert report["summary"]["medium"] == 1
    assert report["findings"][0]["path"] == "src/app.py"
    assert "deleted.py" not in report["skipped_files"]
