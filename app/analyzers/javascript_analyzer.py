import re

from app.models import FileMetric, Finding, FunctionMetric, SourceFile


FUNCTION_PATTERN = re.compile(
    r"(?m)(?:function\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>)"
)

RULES = [
    (
        re.compile(r"\beval\s*\("),
        "critical",
        "security",
        "Use of eval()",
        "Dynamic JavaScript execution can allow arbitrary code execution.",
        "Use JSON.parse or an explicit parser for the expected input format.",
        "SEC201",
    ),
    (
        re.compile(r"\.innerHTML\s*="),
        "high",
        "security",
        "Unsafe innerHTML assignment",
        "Writing untrusted content to innerHTML can create an XSS vulnerability.",
        "Use textContent or sanitize HTML with a trusted library.",
        "SEC202",
    ),
    (
        re.compile(r"\bdocument\.write\s*\("),
        "medium",
        "security",
        "Use of document.write()",
        "document.write can overwrite the page and introduce unsafe markup.",
        "Create DOM nodes explicitly and set safe text content.",
        "SEC203",
    ),
    (
        re.compile(r"(?<![=!])==(?!=)"),
        "low",
        "bug",
        "Loose equality comparison",
        "Type coercion in == can produce surprising results.",
        "Use strict equality (===) unless coercion is deliberate and documented.",
        "JS001",
    ),
    (
        re.compile(r"\bconsole\.log\s*\("),
        "info",
        "maintainability",
        "Console logging left in code",
        "Debug logging can expose internal values and clutter production output.",
        "Use a configurable logger or remove this statement before release.",
        "JS002",
    ),
]


def _line_number(content: str, position: int) -> int:
    return content.count("\n", 0, position) + 1


def _estimated_complexity(content: str) -> int:
    keywords = re.findall(r"\b(?:if|for|while|case|catch)\b|&&|\|\||\?", content)
    return 1 + len(keywords)


def analyze_javascript(source: SourceFile) -> tuple[list[Finding], FileMetric]:
    findings: list[Finding] = []
    lines = source.content.splitlines()
    code_lines = sum(
        bool(line.strip()) and not line.lstrip().startswith(("//", "/*", "*")) for line in lines
    )

    for pattern, severity, category, title, message, suggestion, rule in RULES:
        for match in pattern.finditer(source.content):
            findings.append(
                Finding(
                    file=source.path,
                    line=_line_number(source.content, match.start()),
                    severity=severity,
                    category=category,
                    title=title,
                    message=message,
                    suggestion=suggestion,
                    rule=rule,
                )
            )

    complexity = _estimated_complexity(source.content)
    if complexity > 15:
        findings.append(
            Finding(
                file=source.path,
                line=1,
                severity="medium" if complexity <= 25 else "high",
                category="complexity",
                title="High file complexity",
                message=f"This file has an estimated complexity of {complexity}.",
                suggestion="Extract cohesive functions or modules and flatten nested decisions.",
                rule="CPLX201",
            )
        )

    functions = [
        FunctionMetric(
            name=match.group(1) or match.group(2) or "anonymous",
            line=_line_number(source.content, match.start()),
            complexity=1,
        )
        for match in FUNCTION_PATTERN.finditer(source.content)
    ]
    metric = FileMetric(
        file=source.path,
        language=source.language,
        lines=len(lines),
        code_lines=code_lines,
        complexity=complexity,
        functions=functions,
    )
    return findings, metric
