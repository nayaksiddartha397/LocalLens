from app.analyzers.javascript_analyzer import analyze_javascript
from app.analyzers.python_analyzer import analyze_python
from app.models import SourceFile
from app.services.general_checks import analyze_general
from app.services.similarity import find_similar_files


def test_python_security_and_complexity_findings():
    source = SourceFile(
        path="danger.py",
        language="Python",
        content="""def execute(user_input, cache={}):
    try:
        if user_input:
            return eval(user_input)
    except:
        return None
""",
    )
    findings, metric = analyze_python(source)
    rules = {finding.rule for finding in findings}
    assert {"PY001", "PY002", "SEC101"}.issubset(rules)
    assert metric.complexity >= 4


def test_python_syntax_error_is_reported():
    source = SourceFile("broken.py", "def nope(:\n", "Python")
    findings, metric = analyze_python(source)
    assert findings[0].rule == "PY000"
    assert metric.complexity == 0


def test_javascript_security_findings():
    source = SourceFile(
        path="browser.js",
        language="JavaScript",
        content="const show = (input) => { element.innerHTML = input; console.log(input); };",
    )
    findings, metric = analyze_javascript(source)
    assert {finding.rule for finding in findings} == {"SEC202", "JS002"}
    assert metric.functions[0].name == "show"


def test_hard_coded_secret_detection():
    source = SourceFile("config.py", 'api_key = "super-secret-value"', "Python")
    findings = analyze_general(source)
    assert findings[0].rule == "SEC001"
    assert findings[0].severity == "critical"


def test_similarity_finds_near_duplicate_files():
    sources = [
        SourceFile("one.py", "def total(values):\n return sum(values)\n", "Python"),
        SourceFile("two.py", "def total(values):\n return sum(values)\n", "Python"),
        SourceFile("three.js", "window.alert('different');", "JavaScript"),
    ]
    matches = find_similar_files(sources)
    assert matches
    assert matches[0].file_a == "one.py"
    assert matches[0].file_b == "two.py"
    assert matches[0].score == 1.0
