from __future__ import annotations

from typing import Any

from devops_ai_companion.ai_pr_reviewer import review_files_with_ollama
from devops_ai_companion.github_client import GitHubAuthError, GitHubClient, GitHubError
from devops_ai_companion.ollama import OllamaClient
from devops_ai_companion.pr_reviewer import review_files


def review_github_pull_request(
    client: GitHubClient,
    pull_request_number: int,
    repository: str,
    ai_client: OllamaClient | None = None,
) -> dict[str, Any]:
    pull_request = client.get_pull_request(pull_request_number)
    head = pull_request.get("head") or {}
    head_sha = head.get("sha")
    if not head_sha:
        raise GitHubError("GitHub pull request did not include a head commit")
    head_repository = head.get("repo") or {}
    source_repository = head_repository.get("full_name") or repository

    files = []
    skipped_files = []
    for changed_file in client.get_pull_request_files(pull_request_number):
        path = changed_file.get("filename")
        if not path or changed_file.get("status") == "removed":
            continue
        try:
            content = client.get_file_content(path, head_sha, repository=source_repository)
        except GitHubAuthError:
            raise
        except GitHubError:
            skipped_files.append(path)
            continue
        files.append({"path": path, "content": content})

    report = (
        review_files_with_ollama(files, ai_client)
        if ai_client is not None
        else review_files(files)
    )
    if ai_client is None:
        report["analysis"] = {"engine": "deterministic", "status": "completed"}
    report["pull_request"] = {
        "number": pull_request_number,
        "title": pull_request.get("title", ""),
        "repository": repository,
        "head_sha": head_sha,
    }
    report["skipped_files"] = skipped_files
    incomplete_ai_review = report.get("analysis", {}).get("status") == "partial"
    report["review_status"] = (
        "failed"
        if report["findings"] or skipped_files or incomplete_ai_review
        else "passed"
    )
    return report
