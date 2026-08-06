import ast

from app.models import FileMetric, Finding, FunctionMetric, SourceFile


BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.Try,
    ast.IfExp,
    ast.Match,
    ast.comprehension,
)


def _finding(
    source: SourceFile,
    node: ast.AST,
    severity: str,
    category: str,
    title: str,
    message: str,
    suggestion: str,
    rule: str,
) -> Finding:
    return Finding(
        file=source.path,
        line=getattr(node, "lineno", 1),
        severity=severity,
        category=category,
        title=title,
        message=message,
        suggestion=suggestion,
        rule=rule,
    )


def _complexity(node: ast.AST) -> int:
    score = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCH_NODES):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(1, len(child.values) - 1)
        elif isinstance(child, ast.ExceptHandler):
            score += 1
    return score


class PythonVisitor(ast.NodeVisitor):
    def __init__(self, source: SourceFile):
        self.source = source
        self.findings: list[Finding] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def _check_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        if node.name.startswith("_") is False and ast.get_docstring(node) is None:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "info",
                    "documentation",
                    "Missing function docstring",
                    f"Public function '{node.name}' has no docstring.",
                    "Add a concise docstring describing inputs, output, and important side effects.",
                    "DOC001",
                )
            )

        positional = list(node.args.posonlyargs) + list(node.args.args)
        if positional and positional[0].arg in {"self", "cls"}:
            positional = positional[1:]
        argument_count = len(positional) + len(node.args.kwonlyargs)
        if argument_count > 5:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "low",
                    "maintainability",
                    "Too many function arguments",
                    f"'{node.name}' accepts {argument_count} arguments.",
                    "Group related values into a dataclass or split the function into smaller responsibilities.",
                    "MAINT001",
                )
            )

        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.findings.append(
                    _finding(
                        self.source,
                        default,
                        "high",
                        "bug",
                        "Mutable default argument",
                        "This default object is shared across every function call.",
                        "Use None as the default and create the collection inside the function.",
                        "PY001",
                    )
                )

        end_line = getattr(node, "end_lineno", node.lineno)
        if end_line - node.lineno + 1 > 50:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "medium",
                    "complexity",
                    "Long function",
                    f"'{node.name}' spans {end_line - node.lineno + 1} lines.",
                    "Extract coherent sections into small, independently testable functions.",
                    "CPLX001",
                )
            )

        complexity = _complexity(node)
        if complexity > 10:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "medium" if complexity <= 20 else "high",
                    "complexity",
                    "High cyclomatic complexity",
                    f"'{node.name}' has an estimated complexity of {complexity}.",
                    "Reduce nested branches and extract decision logic into named helpers.",
                    "CPLX002",
                )
            )

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "medium",
                    "bug",
                    "Bare except clause",
                    "This handler also catches interrupts and process-exit signals.",
                    "Catch the narrowest expected exception type.",
                    "PY002",
                )
            )
        elif isinstance(node.type, ast.Name) and node.type.id in {"Exception", "BaseException"}:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "low",
                    "bug",
                    "Overly broad exception handler",
                    f"Catching {node.type.id} can hide unexpected failures.",
                    "Handle specific exception types and log unexpected failures.",
                    "PY003",
                )
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = _call_name(node.func)
        if name in {"eval", "exec"}:
            self.findings.append(
                _finding(
                    self.source,
                    node,
                    "critical",
                    "security",
                    f"Use of {name}()",
                    "Executing dynamic input can allow arbitrary code execution.",
                    "Replace dynamic execution with explicit parsing and a strict allow-list.",
                    "SEC101",
                )
            )
        if name in {"subprocess.run", "subprocess.call", "subprocess.Popen"}:
            for keyword in node.keywords:
                if keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                    self.findings.append(
                        _finding(
                            self.source,
                            node,
                            "high",
                            "security",
                            "Shell execution enabled",
                            "shell=True can allow command injection when any argument is untrusted.",
                            "Pass commands as an argument list and keep shell=False.",
                            "SEC102",
                        )
                    )
        if name.startswith("requests."):
            for keyword in node.keywords:
                if keyword.arg == "verify" and isinstance(keyword.value, ast.Constant) and keyword.value.value is False:
                    self.findings.append(
                        _finding(
                            self.source,
                            node,
                            "high",
                            "security",
                            "TLS verification disabled",
                            "The HTTPS certificate will not be verified.",
                            "Remove verify=False and configure a trusted CA bundle if needed.",
                            "SEC103",
                        )
                    )
        self.generic_visit(node)


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _call_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def analyze_python(source: SourceFile) -> tuple[list[Finding], FileMetric]:
    lines = source.content.splitlines()
    code_lines = sum(bool(line.strip()) and not line.lstrip().startswith("#") for line in lines)
    try:
        tree = ast.parse(source.content, filename=source.path)
    except SyntaxError as exc:
        finding = Finding(
            file=source.path,
            line=exc.lineno or 1,
            severity="high",
            category="bug",
            title="Python syntax error",
            message=exc.msg,
            suggestion="Correct the syntax before running or importing this module.",
            rule="PY000",
        )
        return [finding], FileMetric(source.path, source.language, len(lines), code_lines, 0)

    visitor = PythonVisitor(source)
    visitor.visit(tree)

    module_docstring = ast.get_docstring(tree)
    if module_docstring is None and code_lines:
        visitor.findings.append(
            Finding(
                file=source.path,
                line=1,
                severity="info",
                category="documentation",
                title="Missing module docstring",
                message="The module does not explain its purpose.",
                suggestion="Add a short module-level docstring describing its responsibility.",
                rule="DOC002",
            )
        )

    functions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(FunctionMetric(node.name, node.lineno, _complexity(node)))

    metric = FileMetric(
        file=source.path,
        language=source.language,
        lines=len(lines),
        code_lines=code_lines,
        complexity=_complexity(tree),
        functions=sorted(functions, key=lambda item: item.line),
    )
    return visitor.findings, metric
