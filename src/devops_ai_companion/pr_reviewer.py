from __future__ import annotations

import re
from typing import Iterable


SECRET_PATTERNS = (
    re.compile(r"(?i)\b(api[_ -]?key|access[_ -]?token|github[_ -]?token|client[_ -]?secret|password|pat)\b\s*[=:]\s*[\"']([^\"']{8,})[\"']"),
    re.compile(r"(?i)\b(api[_ -]?key|access[_ -]?token|github[_ -]?token|client[_ -]?secret|password|pat)\b\s*[=:]\s*([^\s,;]{8,})"),
)

DEBUG_PATTERNS = (
    (re.compile(r"\bprint\s*\("), "print statement"),
    (re.compile(r"console\.(log|debug|info|warn|error)\s*\("), "console debug statement"),
    (re.compile(r"\bpdb\.set_trace\s*\("), "Python debugger breakpoint"),
    (re.compile(r"\bbreakpoint\s*\("), "Python debugger breakpoint"),
)


def review_files(files: Iterable[dict[str, str]]) -> dict:
    findings: list[dict[str, str | int]] = []

    for file in files:
        path = file.get("path", "")
        content = file.get("content", "")

        for line_number, line in enumerate(content.splitlines(), start=1):
            for pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": "critical",
                            "category": "hard-coded-secret",
                            "path": path,
                            "line": line_number,
                            "evidence": "Potential credential assignment detected; secret value redacted",
                            "recommendation": "Move the credential to an environment variable or approved secret store.",
                        }
                    )
                    break

            for pattern, description in DEBUG_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": "medium",
                            "category": "debugging-statement",
                            "path": path,
                            "line": line_number,
                            "evidence": f"{description}: {line.strip()[:160]}",
                            "recommendation": "Remove debugging output or replace it with structured application logging.",
                        }
                    )

    findings.sort(key=lambda item: (severity_rank(str(item["severity"])), str(item["path"]), int(item["line"])))
    counts = {severity: sum(1 for item in findings if item["severity"] == severity) for severity in ("critical", "high", "medium", "low")}

    return {
        "status": "reviewed",
        "findings": findings,
        "summary": {
            "total": len(findings),
            "critical": counts["critical"],
            "high": counts["high"],
            "medium": counts["medium"],
            "low": counts["low"],
        },
    }


def severity_rank(severity: str) -> int:
    return {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(severity, 4)
