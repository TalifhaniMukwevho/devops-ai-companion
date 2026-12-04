from __future__ import annotations

import base64
from typing import Any
from urllib.parse import quote

import httpx


class AzureDevOpsError(RuntimeError):
    """Base exception for Azure DevOps REST failures."""


class AzureDevOpsAuthError(AzureDevOpsError):
    """Raised when Azure DevOps rejects credentials."""


class AzureDevOpsClient:
    """Small HTTPX client for pull request REST operations."""

    def __init__(
        self,
        organization_url: str,
        project: str,
        personal_access_token: str,
        *,
        api_version: str = "7.1",
        client: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        if not organization_url.strip():
            raise ValueError("organization_url is required")
        if not project.strip():
            raise ValueError("project is required")
        if not personal_access_token.strip():
            raise ValueError("personal_access_token is required")

        self.organization_url = organization_url.rstrip("/")
        self.project = project
        self.api_version = api_version

        credentials = base64.b64encode(f":{personal_access_token}".encode("utf-8")).decode("ascii")
        headers = {"Authorization": f"Basic {credentials}", "Accept": "application/json"}
        self._client = client or httpx.Client(timeout=timeout)
        self._client.headers.update(headers)

    def list_pull_requests(self, *, status: str = "active") -> list[dict[str, Any]]:
        path = f"/{quote(self.project, safe='')}/_apis/git/pullrequests"
        payload = self._get(path, {"searchCriteria.status": status})
        return payload.get("value", [])

    def get_work_item(self, work_item_id: int) -> dict[str, Any]:
        path = f"/{quote(self.project, safe='')}/_apis/wit/workitems/{work_item_id}"
        return self._get(path)

    def get_pull_request(self, repository_id: str, pull_request_id: int) -> dict[str, Any]:
        path = (
            f"/{quote(self.project, safe='')}/_apis/git/repositories/"
            f"{quote(repository_id, safe='')}/pullrequests/{pull_request_id}"
        )
        return self._get(path)

    def get_changed_files(self, repository_id: str, pull_request_id: int) -> list[dict[str, Any]]:
        iterations = self._get(
            f"/{quote(self.project, safe='')}/_apis/git/repositories/"
            f"{quote(repository_id, safe='')}/pullrequests/{pull_request_id}/iterations"
        )
        if not iterations.get("value"):
            return []

        latest_iteration = iterations["value"][-1]
        iteration_id = latest_iteration["id"]
        changes = self._get(
            f"/{quote(self.project, safe='')}/_apis/git/repositories/"
            f"{quote(repository_id, safe='')}/pullrequests/{pull_request_id}/"
            f"iterations/{iteration_id}/changes"
        )
        return changes.get("changeEntries", [])

    def get_file_content(self, repository_id: str, path: str, branch: str) -> str:
        url_path = (
            f"/{quote(self.project, safe='')}/_apis/git/repositories/"
            f"{quote(repository_id, safe='')}/items"
        )
        query = {
            "api-version": self.api_version,
            "path": path,
            "includeContent": "true",
            "versionDescriptor.version": branch,
            "versionDescriptor.versionType": "branch",
        }
        response = self._client.get(f"{self.organization_url}{url_path}", params=query)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                raise AzureDevOpsAuthError("Azure DevOps credentials were rejected") from exc
            if status_code == 404:
                raise AzureDevOpsError("Azure DevOps file was not found") from exc
            raise AzureDevOpsError(f"Azure DevOps request failed with HTTP {status_code}") from exc
        except httpx.RequestError as exc:
            raise AzureDevOpsError("Could not connect to Azure DevOps") from exc

        return response.text

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "AzureDevOpsClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        query = {"api-version": self.api_version}
        if params:
            query.update(params)

        try:
            response = self._client.get(f"{self.organization_url}{path}", params=query)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                raise AzureDevOpsAuthError("Azure DevOps credentials were rejected") from exc
            if status_code == 404:
                raise AzureDevOpsError("Azure DevOps resource was not found") from exc
            raise AzureDevOpsError(
                f"Azure DevOps request failed with HTTP {status_code}"
            ) from exc
        except httpx.RequestError as exc:
            raise AzureDevOpsError("Could not connect to Azure DevOps") from exc

        if not isinstance(payload, dict):
            raise AzureDevOpsError("Azure DevOps returned an unexpected response")
        return payload
