from __future__ import annotations

import argparse
import os
import sys
from typing import Any

from devops_ai_companion.github_client import GitHubClient, GitHubError
from devops_ai_companion.github_pr_reviewer import review_github_pull_request


def format_github_summary(report: dict[str, Any]) -> str:
    pull_request = report.get("pull_request", {})
    summary = report.get("summary", {})
    lines = [
        "## DevOps AI Companion review",
        "",
        f"Repository: `{_escape_inline(str(pull_request.get('repository', 'unknown')))}`",
        f"Pull request: `#{pull_request.get('number', 'unknown')}`",
        "",
        (
            "Findings: "
            f"{summary.get('total', 0)} total, "
            f"{summary.get('critical', 0)} critical, "
            f"{summary.get('high', 0)} high, "
            f"{summary.get('medium', 0)} medium, "
            f"{summary.get('low', 0)} low"
        ),
        "",
    ]

    findings = report.get("findings", [])
    if findings:
        lines.extend([
            "| Severity | Category | File | Line | Recommendation |",
            "| --- | --- | --- | ---: | --- |",
        ])
        for finding in findings:
            lines.append(
                "| "
                + " | ".join(
                    _escape_table(str(finding.get(key, "")))
                    for key in ("severity", "category", "path", "line", "recommendation")
                )
                + " |"
            )
    else:
        lines.append("No findings matched the current deterministic checks.")

    skipped_files = report.get("skipped_files", [])
    if skipped_files:
        lines.extend(["", "Skipped files (unavailable or not readable as text):"])
        lines.extend(f"- `{_escape_inline(str(path))}`" for path in skipped_files)

    lines.extend([
        "",
        "This read-only report checks for likely hard-coded credentials and debugging statements. It is not a full correctness or security audit.",
        "",
    ])
    return "\n".join(lines)


def _escape_table(value: str) -> str:
    single_line = value.replace("\r", " ").replace("\n", " ")
    return single_line.replace("\\", "\\\\").replace("|", "\\|")


def _escape_inline(value: str) -> str:
    return value.replace("`", "\\`").replace("\r", " ").replace("\n", " ")


def review_exit_code(report: dict[str, Any]) -> int:
    return 1 if report.get("findings") else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a read-only GitHub pull request review summary")
    parser.add_argument("pull_request_number", type=int)
    args = parser.parse_args(argv)

    repository = os.getenv("GITHUB_REPOSITORY", "").strip()
    token = os.getenv("GITHUB_TOKEN", "").strip()
    api_url = os.getenv("GITHUB_API_URL", "https://api.github.com")
    if not repository:
        parser.error("GITHUB_REPOSITORY is required")
    if not token:
        parser.error("GITHUB_TOKEN is required")

    try:
        with GitHubClient(repository, token, api_url=api_url) as client:
            report = review_github_pull_request(client, args.pull_request_number, repository)
    except (GitHubError, ValueError) as exc:
        print(f"GitHub review failed: {exc}", file=sys.stderr)
        return 1

    markdown = format_github_summary(report)
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as summary_file:
            summary_file.write(markdown)
    else:
        print(markdown)
    return review_exit_code(report)


if __name__ == "__main__":
    raise SystemExit(main())
