import re

from app.models import Finding, SourceFile


SECRET_PATTERNS = [
    re.compile(
        r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"
    ),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]


def analyze_general(source: SourceFile) -> list[Finding]:
    findings: list[Finding] = []
    for number, line in enumerate(source.content.splitlines(), start=1):
        if any(pattern.search(line) for pattern in SECRET_PATTERNS):
            findings.append(
                Finding(
                    file=source.path,
                    line=number,
                    severity="critical",
                    category="security",
                    title="Possible hard-coded secret",
                    message="A credential-like value appears to be stored directly in source code.",
                    suggestion="Load secrets from environment variables or a secret manager and rotate exposed values.",
                    rule="SEC001",
                )
            )
        if len(line) > 120:
            findings.append(
                Finding(
                    file=source.path,
                    line=number,
                    severity="low",
                    category="maintainability",
                    title="Very long line",
                    message=f"This line has {len(line)} characters and is difficult to scan.",
                    suggestion="Break the expression into smaller named steps.",
                    rule="STYLE001",
                )
            )
    return findings
