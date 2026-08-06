from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SourceFile:
    path: str
    content: str
    language: str


@dataclass
class Finding:
    file: str
    line: int
    severity: str
    category: str
    title: str
    message: str
    suggestion: str
    rule: str


@dataclass
class FunctionMetric:
    name: str
    line: int
    complexity: int


@dataclass
class FileMetric:
    file: str
    language: str
    lines: int
    code_lines: int
    complexity: int
    functions: list[FunctionMetric] = field(default_factory=list)


@dataclass
class SimilarityMatch:
    file_a: str
    file_b: str
    score: float


@dataclass
class AnalysisReport:
    findings: list[Finding]
    metrics: list[FileMetric]
    similarities: list[SimilarityMatch]
    documentation: str
    ai_review: str | None = None
    ai_error: str | None = None
    skipped_files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        findings = sorted(
            self.findings,
            key=lambda item: (
                {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}.get(
                    item.severity, 5
                ),
                item.file,
                item.line,
            ),
        )
        result = asdict(self)
        result["findings"] = [asdict(item) for item in findings]
        result["summary"] = {
            "files": len(self.metrics),
            "lines": sum(metric.lines for metric in self.metrics),
            "issues": len(self.findings),
            "critical": sum(item.severity == "critical" for item in self.findings),
            "high": sum(item.severity == "high" for item in self.findings),
            "medium": sum(item.severity == "medium" for item in self.findings),
            "low": sum(item.severity == "low" for item in self.findings),
            "average_complexity": round(
                sum(metric.complexity for metric in self.metrics) / len(self.metrics), 1
            )
            if self.metrics
            else 0,
        }
        return result
