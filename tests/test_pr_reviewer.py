from devops_ai_companion.pr_reviewer import review_files


def test_review_detects_hard_coded_secret_and_redacts_value():
    report = review_files([
        {
            "path": "/src/settings.py",
            "content": 'api_key = "abcdefghijklmnopqrstuvwxyz"\nprint("starting")\n',
        }
    ])

    categories = [finding["category"] for finding in report["findings"]]
    assert "hard-coded-secret" in categories
    assert "debugging-statement" in categories
    assert report["summary"] == {"total": 2, "critical": 1, "high": 0, "medium": 1, "low": 0}

    evidence = " ".join(finding["evidence"] for finding in report["findings"])
    assert "abcdefghijklmnopqrstuvwxyz" not in evidence


def test_review_returns_clean_result_for_regular_code():
    report = review_files([
        {
            "path": "/src/service.py",
            "content": "def calculate_total(items):\n    return sum(items)\n",
        }
    ])

    assert report["status"] == "reviewed"
    assert report["findings"] == []
    assert report["summary"]["total"] == 0


def test_review_detects_github_token_assignment_without_exposing_value():
    token = "ghp_abcdefghijklmnopqrstuvwxyz123456"
    report = review_files([{"path": "settings.py", "content": f'github_token = "{token}"'}])

    assert report["findings"][0]["category"] == "hard-coded-secret"
    assert token not in str(report)


def test_review_handles_multiple_findings_on_one_file():
    report = review_files([
        {
            "path": "/web/app.js",
            "content": "console.log(data);\nconsole.debug(result);\n",
        }
    ])

    assert report["summary"]["medium"] == 2
    assert all(finding["path"] == "/web/app.js" for finding in report["findings"])
