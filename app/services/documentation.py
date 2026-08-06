import ast
import re

from app.models import FileMetric, SourceFile


def _python_symbols(source: SourceFile) -> list[str]:
    try:
        tree = ast.parse(source.content)
    except SyntaxError:
        return []
    symbols = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            symbols.append(f"class `{node.name}`")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(f"function `{node.name}()`")
    return symbols


def _javascript_symbols(source: SourceFile) -> list[str]:
    pattern = re.compile(
        r"(?m)(?:function\s+([A-Za-z_$][\w$]*)|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>|class\s+([A-Za-z_$][\w$]*))"
    )
    return [f"symbol `{next(group for group in match.groups() if group)}`" for match in pattern.finditer(source.content)]


def generate_documentation(sources: list[SourceFile], metrics: list[FileMetric]) -> str:
    metric_lookup = {metric.file: metric for metric in metrics}
    output = [
        "# Codebase overview",
        "",
        f"This review contains {len(sources)} supported source file(s).",
        "",
        "## Files",
        "",
    ]
    for source in sorted(sources, key=lambda item: item.path):
        metric = metric_lookup[source.path]
        symbols = _python_symbols(source) if source.language == "Python" else _javascript_symbols(source)
        output.append(f"### `{source.path}`")
        output.append("")
        output.append(
            f"{source.language} source with {metric.code_lines} code lines and estimated complexity {metric.complexity}."
        )
        if symbols:
            output.append("")
            output.append("Exposes " + ", ".join(symbols[:12]) + ".")
        output.append("")
    output.extend(
        [
            "## Maintenance notes",
            "",
            "Review high-severity findings first, add tests around complex functions, and keep public interfaces documented.",
        ]
    )
    return "\n".join(output)
