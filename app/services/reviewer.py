from app.analyzers.javascript_analyzer import analyze_javascript
from app.analyzers.python_analyzer import analyze_python
from app.models import AnalysisReport, SourceFile
from app.services.documentation import generate_documentation
from app.services.general_checks import analyze_general
from app.services.ollama_client import OllamaError, review_with_ollama
from app.services.similarity import find_similar_files


def review_sources(
    sources: list[SourceFile],
    skipped_files: list[str] | None = None,
    use_ollama: bool = False,
    ollama_url: str = "http://localhost:11434",
    ollama_model: str = "qwen2.5-coder:3b",
    ollama_timeout: int = 90,
) -> AnalysisReport:
    findings = []
    metrics = []

    for source in sources:
        findings.extend(analyze_general(source))
        if source.language == "Python":
            language_findings, metric = analyze_python(source)
        else:
            language_findings, metric = analyze_javascript(source)
        findings.extend(language_findings)
        metrics.append(metric)

    report = AnalysisReport(
        findings=findings,
        metrics=metrics,
        similarities=find_similar_files(sources),
        documentation=generate_documentation(sources, metrics),
        skipped_files=skipped_files or [],
    )

    if use_ollama:
        try:
            report.ai_review = review_with_ollama(
                sources,
                findings,
                base_url=ollama_url,
                model=ollama_model,
                timeout=ollama_timeout,
            )
        except OllamaError as exc:
            report.ai_error = str(exc)
    return report
