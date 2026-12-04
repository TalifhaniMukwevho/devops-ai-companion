import base64
import httpx
import pytest

from devops_ai_companion.github_client import GitHubAuthError, GitHubClient, GitHubError


def make_client(handler):
    return GitHubClient(
        "octo-org/demo-repo",
        "test-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_list_pull_requests_uses_bearer_token_and_read_only_endpoint():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/repos/octo-org/demo-repo/pulls"
        assert request.url.params["state"] == "open"
        assert request.headers["authorization"] == "Bearer test-token"
        assert request.headers["accept"] == "application/vnd.github+json"
        return httpx.Response(200, json=[{"number": 17, "title": "Review me"}])

    client = make_client(handler)
    assert client.list_pull_requests() == [{"number": 17, "title": "Review me"}]
    client.close()


def test_pull_request_files_are_paginated():
    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        if page == 1:
            return httpx.Response(200, json=[{"filename": f"file-{index}.py"} for index in range(100)])
        return httpx.Response(200, json=[{"filename": "last.py"}])

    client = make_client(handler)
    files = client.get_pull_request_files(17)

    assert len(files) == 101
    assert files[-1]["filename"] == "last.py"
    client.close()


def test_get_file_content_decodes_content_at_requested_ref():
    source = "api_key = 'abcdefghijklmno'\n"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/contents/src/app.py")
        assert request.url.params["ref"] == "head-sha"
        return httpx.Response(
            200,
            json={
                "encoding": "base64",
                "content": base64.b64encode(source.encode()).decode(),
            },
        )

    client = make_client(handler)
    assert client.get_file_content("src/app.py", "head-sha") == source
    client.close()


def test_authentication_errors_are_sanitized():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"message": "bad token"})

    client = make_client(handler)
    with pytest.raises(GitHubAuthError, match="credentials were rejected") as error:
        client.list_pull_requests()

    assert "bad token" not in str(error.value)
    client.close()


def test_invalid_repository_and_unreadable_content_raise_clear_errors():
    with pytest.raises(ValueError, match="owner/name"):
        GitHubClient("just-owner", "token")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"encoding": "none", "content": ""})

    client = make_client(handler)
    with pytest.raises(GitHubError, match="not available as base64 text"):
        client.get_file_content("large.bin", "head-sha")
    client.close()
