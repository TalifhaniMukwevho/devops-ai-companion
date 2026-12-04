from __future__ import annotations

from fastmcp import FastMCP

from devops_ai_companion.azure_devops import AzureDevOpsClient, AzureDevOpsError
from devops_ai_companion.config import Settings
from devops_ai_companion.github_client import GitHubAuthError, GitHubClient, GitHubError
from devops_ai_companion.logging_setup import configure_logging
from devops_ai_companion.ollama import OllamaClient
from devops_ai_companion.pr_reviewer import review_files
from devops_ai_companion.salesforce_package_generator import build_package_zip
from devops_ai_companion.salesforce_story_analyser import analyse_user_story
from devops_ai_companion.status import get_status


mcp = FastMCP("DevOps AI Companion")


@mcp.tool()
def status() -> dict:
    """Return local application and integration status without exposing secrets."""
    return get_status(Settings.from_environment())


def _azure_client(settings: Settings) -> AzureDevOpsClient:
    if not settings.azure_devops_org_url:
        raise ValueError("AZURE_DEVOPS_ORG_URL is required")
    if not settings.azure_devops_project:
        raise ValueError("AZURE_DEVOPS_PROJECT is required")
    if not settings.azure_devops_pat:
        raise ValueError("AZURE_DEVOPS_PAT is required")

    return AzureDevOpsClient(
        settings.azure_devops_org_url,
        settings.azure_devops_project,
        settings.azure_devops_pat,
    )


def _github_client(settings: Settings, repository: str | None = None) -> GitHubClient:
    selected_repository = repository or settings.github_repository
    if not selected_repository:
        raise ValueError("Set GITHUB_REPOSITORY or provide repository as owner/name")
    if not settings.github_token:
        raise ValueError("GITHUB_TOKEN is required")
    return GitHubClient(
        selected_repository,
        settings.github_token,
        api_url=settings.github_api_url,
    )


@mcp.tool()
def azure_list_pull_requests(status: str = "active") -> list[dict]:
    """List Azure DevOps pull requests. Status is normally active, completed, or abandoned."""
    with _azure_client(Settings.from_environment()) as client:
        return client.list_pull_requests(status=status)


@mcp.tool()
def azure_list_changed_files(repository_id: str, pull_request_id: int) -> list[dict]:
    """List files changed in the latest Azure DevOps pull request iteration."""
    with _azure_client(Settings.from_environment()) as client:
        return client.get_changed_files(repository_id, pull_request_id)


@mcp.tool()
def github_list_pull_requests(state: str = "open", repository: str | None = None) -> list[dict]:
    """List GitHub pull requests using read-only API access."""
    with _github_client(Settings.from_environment(), repository) as client:
        return client.list_pull_requests(state=state)


@mcp.tool()
def github_review_pull_request(pull_request_number: int, repository: str | None = None) -> dict:
    """Review changed GitHub pull request source files without posting a review or changing GitHub."""
    settings = Settings.from_environment()
    selected_repository = repository or settings.github_repository
    with _github_client(settings, repository) as client:
        pull_request = client.get_pull_request(pull_request_number)
        head = pull_request.get("head") or {}
        head_sha = head.get("sha")
        if not head_sha:
            raise GitHubError("GitHub pull request did not include a head commit")

        changed_files = client.get_pull_request_files(pull_request_number)
        files = []
        skipped_files = []
        for changed_file in changed_files:
            path = changed_file.get("filename")
            if not path or changed_file.get("status") == "removed":
                continue
            try:
                content = client.get_file_content(path, head_sha)
            except GitHubAuthError:
                raise
            except GitHubError:
                skipped_files.append(path)
                continue
            files.append({"path": path, "content": content})

        report = review_files(files)
        report["pull_request"] = {
            "number": pull_request_number,
            "title": pull_request.get("title", ""),
            "repository": selected_repository,
            "head_sha": head_sha,
        }
        report["skipped_files"] = skipped_files
        return report


@mcp.tool()
def ollama_generate(prompt: str, system: str | None = None) -> dict:
    """Generate text through a local Ollama server. No paid AI service is used."""
    settings = Settings.from_environment()
    with OllamaClient(settings.ollama_base_url, settings.ollama_model) as client:
        return client.generate(prompt, system=system)


@mcp.tool()
def generate_salesforce_package(
    metadata_types: list[str] | None = None,
    work_item_id: int | None = None,
    api_version: str = "60.0",
) -> dict:
    """Generate package planning documents and an in-memory ZIP without deploying or writing files."""
    types = list(metadata_types or [])

    if work_item_id is not None:
        with _azure_client(Settings.from_environment()) as client:
            work_item = client.get_work_item(work_item_id)
        story_analysis = analyse_user_story(work_item)
        types.extend(story_analysis["salesforce_metadata"])

    return build_package_zip(types, api_version)


@mcp.tool()
def analyse_salesforce_user_story(work_item_id: int) -> dict:
    """Retrieve and analyse an Azure DevOps user story for requirements and Salesforce metadata."""
    with _azure_client(Settings.from_environment()) as client:
        work_item = client.get_work_item(work_item_id)
    return analyse_user_story(work_item)


@mcp.tool()
def review_pull_request(repository_id: str, pull_request_id: int) -> dict:
    """Review source text from changed files without approving or modifying the pull request."""
    with _azure_client(Settings.from_environment()) as client:
        pull_request = client.get_pull_request(repository_id, pull_request_id)
        source_ref = pull_request["sourceRefName"]
        source_branch = source_ref.removeprefix("refs/heads/")
        changed_files = client.get_changed_files(repository_id, pull_request_id)

        files = []
        for change in changed_files:
            item = change.get("item") or {}
            path = item.get("path")
            if not path:
                continue
            if change.get("changeType") == "delete":
                continue
            try:
                content = client.get_file_content(repository_id, path, source_branch)
            except AzureDevOpsError:
                continue
            files.append({"path": path, "content": content})

        report = review_files(files)
        report["pull_request"] = {
            "id": pull_request_id,
            "title": pull_request.get("title", ""),
            "source_branch": source_branch,
        }
        return report


def main() -> None:
    settings = Settings.from_environment()
    configure_logging(settings.log_level)
    mcp.run()


if __name__ == "__main__":
    main()
