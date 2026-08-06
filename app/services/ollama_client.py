import json

import requests

from app.models import Finding, SourceFile


class OllamaError(RuntimeError):
    pass


def ollama_status(base_url: str, timeout: int = 3) -> dict:
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=timeout)
        response.raise_for_status()
        payload = response.json()
        return {
            "available": True,
            "models": [model.get("name", "") for model in payload.get("models", [])],
        }
    except (requests.RequestException, ValueError):
        return {"available": False, "models": []}


def review_with_ollama(
    sources: list[SourceFile],
    findings: list[Finding],
    base_url: str,
    model: str,
    timeout: int,
) -> str:
    selected = sorted(sources, key=lambda source: len(source.content))[:8]
    code_budget = 20_000
    snippets = []
    for source in selected:
        if code_budget <= 0:
            break
        content = source.content[:code_budget]
        snippets.append(f"FILE: {source.path}\n```\n{content}\n```")
        code_budget -= len(content)

    compact_findings = [
        {
            "file": item.file,
            "line": item.line,
            "severity": item.severity,
            "title": item.title,
        }
        for item in findings[:30]
    ]
    prompt = (
        "You are a senior code reviewer. Review the supplied files and static-analysis findings. "
        "Return concise Markdown with sections: Overall assessment, Top risks, Recommended fixes, "
        "and Documentation suggestions. Do not invent files or line numbers.\n\n"
        f"STATIC FINDINGS:\n{json.dumps(compact_findings, indent=2)}\n\n"
        + "\n\n".join(snippets)
    )
    try:
        response = requests.post(
            f"{base_url}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=timeout,
        )
        response.raise_for_status()
        text = response.json().get("response", "").strip()
    except (requests.RequestException, ValueError) as exc:
        raise OllamaError(f"Could not complete the Ollama review: {exc}") from exc
    if not text:
        raise OllamaError("Ollama returned an empty review")
    return text
