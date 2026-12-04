from devops_ai_companion.github_review_cli import format_github_summary, review_exit_code


def test_review_fails_when_findings_exist():
    assert review_exit_code({"findings": [{"severity": "medium"}]}) == 1


def test_review_passes_when_no_findings_exist():
    assert review_exit_code({"findings": []}) == 0


def test_review_fails_when_ai_review_is_partial():
    assert review_exit_code({"findings": [], "analysis": {"status": "partial"}}) == 1


def test_review_fails_when_files_were_skipped():
    assert review_exit_code({"findings": [], "skipped_files": ["large.bin"]}) == 1


def test_summary_reports_findings_without_source_evidence():
    report = {
        "pull_request": {"repository": "octo-org/demo-repo", "number": 17},
        "review_status": "failed",
        "summary": {"total": 1, "critical": 1, "high": 0, "medium": 0, "low": 0},
        "findings": [
            {
                "severity": "critical",
                "category": "hard-coded-secret",
                "path": "src/settings.py",
                "line": 8,
                "evidence": "Sensitive line contents should not be published",
                "recommendation": "Move the value to a secret store.",
            }
        ],
        "skipped_files": [],
    }

    markdown = format_github_summary(report)

    assert "octo-org/demo-repo" in markdown
    assert "critical" in markdown
    assert "Review result: **FAILED**" in markdown
    assert "src/settings.py" in markdown
    assert "Sensitive line contents should not be published" not in markdown


def test_summary_escapes_untrusted_file_names():
    report = {
        "pull_request": {"repository": "octo-org/demo-repo", "number": 17},
        "summary": {"total": 1, "critical": 0, "high": 0, "medium": 1, "low": 0},
        "findings": [
            {
                "severity": "medium",
                "category": "debugging-statement",
                "path": "file|\n## Injected heading",
                "line": 1,
                "recommendation": "Remove output.",
            }
        ],
        "skipped_files": [],
    }

    markdown = format_github_summary(report)

    assert "file\\| ## Injected heading" in markdown
    assert "\n## Injected heading" not in markdown
