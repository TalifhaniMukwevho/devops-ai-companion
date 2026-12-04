from __future__ import annotations

import base64
import binascii
from typing import Any
from urllib.parse import quote

import httpx


class GitHubError(RuntimeError):
    """Base exception for GitHub API failures."""


class GitHubAuthError(GitHubError):
    """Raised when GitHub rejects the configured token."""


class GitHubClient:
    """Read-only GitHub REST API client for pull request review workflows."""

    def __init__(
        self,
        repository: str,
        token: str,
        *,
        api_url: str = "https://api.github.com",
        client: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        if repository.count("/") != 1 or any(not part.strip() for part in repository.split("/")):
            raise ValueError("repository must use the owner/name format")
        if not token.strip():
            raise ValueError("token is required")
        if not api_url.strip():
            raise ValueError("api_url is required")

        self.repository = repository
        self.api_url = api_url.rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)
        self._client.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

    def list_pull_requests(self, *, state: str = "open") -> list[dict[str, Any]]:
        pull_requests: list[dict[str, Any]] = []
        page = 1
        while page <= 30:
            result = self._get_json(
                f"/repos/{quote(self.repository, safe='/')}/pulls",
                {"state": state, "per_page": 100, "page": page},
            )
            if not isinstance(result, list):
                raise GitHubError("GitHub returned an unexpected pull request response")
            pull_requests.extend(result)
            if len(result) < 100:
                break
            page += 1
        return pull_requests

    def get_pull_request(self, pull_request_number: int) -> dict[str, Any]:
        payload = self._get_json(
            f"/repos/{quote(self.repository, safe='/')}/pulls/{pull_request_number}"
        )
        if not isinstance(payload, dict):
            raise GitHubError("GitHub returned an unexpected pull request response")
        return payload

    def get_pull_request_files(self, pull_request_number: int) -> list[dict[str, Any]]:
        files: list[dict[str, Any]] = []
        page = 1
        while page <= 30:
            result = self._get_json(
                f"/repos/{quote(self.repository, safe='/')}/pulls/{pull_request_number}/files",
                {"per_page": 100, "page": page},
            )
            if not isinstance(result, list):
                raise GitHubError("GitHub returned an unexpected pull request files response")
            files.extend(result)
            if len(result) < 100:
                break
            page += 1
        return files

    def get_file_content(self, path: str, ref: str, *, repository: str | None = None) -> str:
        encoded_path = quote(path.lstrip("/"), safe="/")
        source_repository = repository or self.repository
        if source_repository.count("/") != 1 or any(
            not part.strip() for part in source_repository.split("/")
        ):
            raise ValueError("repository must use the owner/name format")
        payload = self._get_json(
            f"/repos/{quote(source_repository, safe='/')}/contents/{encoded_path}",
            {"ref": ref},
        )
        if not isinstance(payload, dict) or payload.get("encoding") != "base64":
            raise GitHubError("GitHub file content is not available as base64 text")
        encoded_content = payload.get("content")
        if not isinstance(encoded_content, str):
            raise GitHubError("GitHub returned an unexpected file content response")
        try:
            raw = base64.b64decode(encoded_content, validate=False)
            return raw.decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
            raise GitHubError("GitHub file content is not valid UTF-8 text") from exc

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _get_json(
        self,
        path: str,
        params: dict[str, str | int] | None = None,
    ) -> Any:
        try:
            response = self._client.get(f"{self.api_url}{path}", params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                raise GitHubAuthError("GitHub credentials were rejected or lack read permission") from exc
            if status_code == 404:
                raise GitHubError("GitHub repository or resource was not found") from exc
            raise GitHubError(f"GitHub request failed with HTTP {status_code}") from exc
        except httpx.RequestError as exc:
            raise GitHubError("Could not connect to GitHub") from exc
        except ValueError as exc:
            raise GitHubError("GitHub returned invalid JSON") from exc
