import base64

import httpx
import pytest

from devops_ai_companion.azure_devops import (
    AzureDevOpsAuthError,
    AzureDevOpsClient,
    AzureDevOpsError,
)


def test_list_pull_requests_uses_basic_auth_and_project_path():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/example/Example Project/_apis/git/pullrequests"
        assert request.url.params["api-version"] == "7.1"
        assert request.url.params["searchCriteria.status"] == "active"
        assert request.headers["authorization"] == "Basic " + base64.b64encode(b":test-pat").decode()
        return httpx.Response(200, json={"value": [{"pullRequestId": 42}]})

    client = AzureDevOpsClient(
        "https://dev.azure.com/example",
        "Example Project",
        "test-pat",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.list_pull_requests()

    assert result == [{"pullRequestId": 42}]
    client.close()


def test_get_changed_files_reads_latest_iteration():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/iterations"):
            return httpx.Response(200, json={"value": [{"id": 1}, {"id": 3}]})
        if request.url.path.endswith("/iterations/3/changes"):
            return httpx.Response(200, json={"changeEntries": [{"item": {"path": "/src/app.py"}}]})
        raise AssertionError(f"Unexpected request: {request.url}")

    client = AzureDevOpsClient(
        "https://dev.azure.com/example",
        "Project",
        "test-pat",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.get_changed_files("repo-id", 42)

    assert result == [{"item": {"path": "/src/app.py"}}]
    client.close()


def test_get_work_item_uses_wit_project_path():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/example/Project/_apis/wit/workitems/101"
        assert request.url.params["api-version"] == "7.1"
        return httpx.Response(200, json={"id": 101, "fields": {"System.Title": "Story"}})

    client = AzureDevOpsClient(
        "https://dev.azure.com/example",
        "Project",
        "test-pat",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.get_work_item(101)

    assert result["id"] == 101
    client.close()


def test_get_file_content_requests_source_branch():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/items")
        assert request.url.params["path"] == "/src/app.py"
        assert request.url.params["versionDescriptor.version"] == "feature/login"
        assert request.url.params["versionDescriptor.versionType"] == "branch"
        return httpx.Response(200, text="print('hello')")

    client = AzureDevOpsClient(
        "https://dev.azure.com/example",
        "Project",
        "test-pat",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    result = client.get_file_content("repo-id", "/src/app.py", "feature/login")

    assert result == "print('hello')"
    client.close()


def test_authentication_error_is_translated():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"message": "Unauthorized"})

    client = AzureDevOpsClient(
        "https://dev.azure.com/example",
        "Project",
        "bad-pat",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(AzureDevOpsAuthError):
        client.list_pull_requests()

    client.close()


def test_connection_error_is_translated():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    client = AzureDevOpsClient(
        "https://dev.azure.com/example",
        "Project",
        "test-pat",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(AzureDevOpsError, match="Could not connect"):
        client.list_pull_requests()

    client.close()
