
"""Static code analysis for Python, JavaScript and Java files.

The tools inspect source code. They never execute submitted code.
"""

import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path

from radon.complexity import cc_visit
from radon.metrics import mi_visit
from radon.raw import analyze


def normalize_code(code):
    """Normalize Windows and Mac line endings."""
    return code.replace("\r\n", "\n").replace("\r", "\n")


def finding(severity, issue, file, line=None, explanation="", suggestion=""):
    """Create a finding in a consistent format."""
    return {
        "severity": severity,
        "issue": str(issue),
        "file_name": file,
        "line_number": line,
        "explanation": str(explanation),
        "suggestion": str(suggestion),
    }


def run_json(args, cwd):
    """Run a static-analysis tool and safely read its JSON output."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        if not result.stdout.strip():
            return None, result.stderr.strip() or "No output returned"

        return json.loads(result.stdout), None

    except subprocess.TimeoutExpired:
        return None, "Analysis tool timed out"

    except json.JSONDecodeError:
        return None, "Analysis tool returned invalid JSON"

    except OSError as error:
        return None, str(error)


def analyse_python(name, code):
    """Analyse Python syntax, quality, complexity and security."""
    found = []
    metrics = {}

    try:
        tree = ast.parse(code, filename=name)
        nodes = list(ast.walk(tree))

        functions = [
            node for node in nodes
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        classes = [
            node for node in nodes
            if isinstance(node, ast.ClassDef)
        ]

        function_lengths = [
            node.end_lineno - node.lineno + 1
            for node in functions
            if node.end_lineno is not None
        ]

        metrics = {
            "lines": analyze(code).loc,
            "classes": len(classes),
            "functions": len(functions),
            "avg_function_length": (
                round(sum(function_lengths) / len(function_lengths), 1)
                if function_lengths else 0
            ),
            "maintainability": round(mi_visit(code, True), 1),
            "max_complexity": max(
                (block.complexity for block in cc_visit(code)),
                default=0,
            ),
        }

    except SyntaxError as error:
        found.append(
            finding(
                "high",
                "Python syntax error",
                name,
                error.lineno,
                error.msg,
                "Correct the syntax error before running the program.",
            )
        )
        return found, metrics

    except (ValueError, TypeError) as error:
        found.append(
            finding(
                "medium",
                "Could not calculate Python metrics",
                name,
                explanation=str(error),
            )
        )

    return found, metrics


def analyse_javascript(name, code):
    """Analyse JavaScript syntax and identify common risky patterns."""
    found = []
    metrics = {}

    try:
        import esprima

    except ImportError:
        found.append(
            finding(
                "medium",
                "JavaScript analysis dependency missing",
                name,
                explanation="The Esprima package is not installed.",
                suggestion="Install the esprima package in the backend environment.",
            )
        )
        return found, metrics

    try:
        tree = esprima.parseScript(code, loc=True, tolerant=False)

        functions = 0
        classes = 0
        complexity = 1

        def inspect(node):
            nonlocal functions, classes, complexity

            if isinstance(node, dict):
                node_type = node.get("type")

                if node_type in (
                    "FunctionDeclaration",
                    "FunctionExpression",
                    "ArrowFunctionExpression",
                ):
                    functions += 1

                if node_type == "ClassDeclaration":
                    classes += 1

                if node_type in (
                    "IfStatement",
                    "ForStatement",
                    "ForInStatement",
                    "ForOfStatement",
                    "WhileStatement",
                    "DoWhileStatement",
                    "ConditionalExpression",
                    "CatchClause",
                    "LogicalExpression",
                ):
                    complexity += 1

                if node_type == "CallExpression":
                    callee = node.get("callee", {})

                    if (
                        isinstance(callee, dict)
                        and callee.get("type") == "Identifier"
                        and callee.get("name") == "eval"
                    ):
                        found.append(
                            finding(
                                "high",
                                "Use of eval()",
                                name,
                                node.get("loc", {}).get("start", {}).get("line"),
                                "eval() executes dynamically supplied JavaScript.",
                                "Avoid eval() and use safer alternatives.",
                            )
                        )

                if node_type == "NewExpression":
                    callee = node.get("callee", {})

                    if (
                        isinstance(callee, dict)
                        and callee.get("name") == "Function"
                    ):
                        found.append(
                            finding(
                                "high",
                                "Dynamic Function constructor",
                                name,
                                node.get("loc", {}).get("start", {}).get("line"),
                                "The Function constructor dynamically creates executable code.",
                                "Avoid dynamically constructing executable code.",
                            )
                        )

                if node_type == "AssignmentExpression":
                    left = node.get("left", {})

                    if (
                        isinstance(left, dict)
                        and left.get("type") == "MemberExpression"
                        and left.get("property", {}).get("name") == "innerHTML"
                    ):
                        found.append(
                            finding(
                                "medium",
                                "Assignment to innerHTML",
                                name,
                                node.get("loc", {}).get("start", {}).get("line"),
                                "Unsafe HTML insertion can introduce cross-site scripting risks.",
                                "Use textContent or sanitize untrusted HTML.",
                            )
                        )

                for value in node.values():
                    inspect(value)

            elif isinstance(node, list):
                for item in node:
                    inspect(item)

        inspect(tree.toDict())

        metrics = {
            "lines": len(code.splitlines()),
            "classes": classes,
            "functions": functions,
            "avg_function_length": 0,
            "maintainability": None,
            "max_complexity": complexity,
        }

    except Exception as error:
        line = getattr(error, "lineNumber", None)

        found.append(
            finding(
                "high",
                "JavaScript syntax error",
                name,
                line,
                str(error),
                "Correct the JavaScript syntax before reviewing the code.",
            )
        )

    dangerous_patterns = [
        (
            r"document\s*\.\s*write\s*\(",
            "Use of document.write()",
            "Avoid document.write() and use safer DOM manipulation.",
        ),
    ]

    for pattern, issue, suggestion in dangerous_patterns:
        for match in re.finditer(pattern, code):
            line = code.count("\n", 0, match.start()) + 1

            found.append(
                finding(
                    "medium",
                    issue,
                    name,
                    line,
                    "This browser API can cause security or performance problems.",
                    suggestion,
                )
            )

    return found, metrics


def analyse_eslint(name, code):
    """Run ESLint on JavaScript source without executing it."""
    found = []

    backend_dir = Path(__file__).resolve().parents[1]
    eslint_script = (
        backend_dir / "node_modules" / "eslint" / "bin" / "eslint.js"
    )
    node = shutil.which("node")

    if not node or not eslint_script.exists():
        found.append(
            finding(
                "low",
                "ESLint could not start",
                name,
                explanation="Node.js or the ESLint installation was not found.",
                suggestion="Check the Node.js and ESLint installations.",
            )
        )
        return found

    try:
        result = subprocess.run(
            [
                node,
                str(eslint_script),
                "--stdin",
                "--stdin-filename",
                Path(name).name,
                "--format",
                "json",
            ],
            input=code,
            cwd=backend_dir,
            capture_output=True,
            text=True,
            timeout=30,
        )

        if not result.stdout.strip():
            found.append(
                finding(
                    "low",
                    "ESLint returned no results",
                    name,
                    explanation=result.stderr.strip() or "No output received.",
                    suggestion="Check the ESLint configuration.",
                )
            )
            return found

        reports = json.loads(result.stdout)

        for report in reports:
            for message in report.get("messages", []):
                severity = (
                    "high" if message.get("severity") == 2
                    else "medium"
                )

                rule = message.get("ruleId") or "ESLint"

                found.append(
                    finding(
                        severity,
                        f"ESLint: {rule}",
                        name,
                        message.get("line"),
                        message.get("message", "JavaScript issue detected."),
                        "Review this warning and follow JavaScript best practices.",
                    )
                )

    except subprocess.TimeoutExpired:
        found.append(
            finding(
                "low",
                "ESLint timed out",
                name,
                suggestion="Try reviewing a smaller JavaScript file.",
            )
        )

    except (OSError, json.JSONDecodeError) as error:
        found.append(
            finding(
                "low",
                "ESLint analysis failed",
                name,
                explanation=str(error),
                suggestion="Check the ESLint installation and configuration.",
            )
        )

    return found


def analyse_java(name, code):
    """Analyse Java syntax, classes, methods and common security risks."""
    found = []
    metrics = {}

    try:
        import javalang

    except ImportError:
        found.append(
            finding(
                "medium",
                "Java analysis dependency missing",
                name,
                explanation="The javalang package is not installed.",
                suggestion="Install javalang in the backend environment.",
            )
        )
        return found, metrics

    try:
        tree = javalang.parse.parse(code)

        classes = 0
        methods = 0
        method_lengths = []
        complexity = 1

        for path, node in tree:
            node_type = type(node).__name__

            if node_type in (
                "ClassDeclaration",
                "InterfaceDeclaration",
                "EnumDeclaration",
                "AnnotationDeclaration",
            ):
                classes += 1

            if node_type in ("MethodDeclaration", "ConstructorDeclaration"):
                methods += 1

                if node.position and node.body:
                    body_lines = [
                        item.position.line
                        for item in node.body
                        if item.position
                    ]

                    if body_lines:
                        method_lengths.append(
                            max(body_lines) - node.position.line + 1
                        )

            if node_type in (
                "IfStatement",
                "ForStatement",
                "WhileStatement",
                "DoStatement",
                "SwitchStatementCase",
                "TernaryExpression",
                "CatchClause",
            ):
                complexity += 1

        metrics = {
            "lines": len(code.splitlines()),
            "classes": classes,
            "functions": methods,
            "avg_function_length": (
                round(sum(method_lengths) / len(method_lengths), 1)
                if method_lengths else 0
            ),
            "maintainability": None,
            "max_complexity": complexity,
        }

    except (javalang.parser.JavaSyntaxError, TypeError, ValueError) as error:
        position = getattr(error, "position", None)
        line = getattr(position, "line", None)

        found.append(
            finding(
                "high",
                "Java syntax error",
                name,
                line,
                str(error) or "The Java source code could not be parsed.",
                "Correct the Java syntax before reviewing the code.",
            )
        )
        return found, metrics

    dangerous_patterns = [
        (
            r"\bRuntime\s*\.\s*getRuntime\s*\(\s*\)\s*\.\s*exec\s*\(",
            "Runtime command execution",
            "Avoid executing operating-system commands from untrusted input.",
        ),
        (
            r"\bnew\s+ProcessBuilder\s*\(",
            "ProcessBuilder command execution",
            "Validate all command arguments and avoid untrusted input.",
        ),
        (
            r"\bStatement\s+\w+\s*=.*\bcreateStatement\s*\(",
            "Potentially unsafe SQL statement",
            "Use PreparedStatement with parameterized queries.",
        ),
    ]

    for pattern, issue, suggestion in dangerous_patterns:
        for match in re.finditer(pattern, code):
            line = code.count("\n", 0, match.start()) + 1

            found.append(
                finding(
                    "medium",
                    issue,
                    name,
                    line,
                    "This Java code pattern may introduce security risks.",
                    suggestion,
                )
            )

    return found, metrics


def analyse(files):
    """Analyse all submitted Python, JavaScript and Java source files."""
    found = []
    metrics = {}

    python_files = {}
    javascript_files = {}
    java_files = {}

    for name, content in files.items():
        code = normalize_code(content)

        if name.lower().endswith(".py"):
            python_files[name] = code

        elif name.lower().endswith((".js", ".jsx")):
            javascript_files[name] = code

        elif name.lower().endswith(".java"):
            java_files[name] = code

    # Python analysis
    for name, code in python_files.items():
        results, file_metrics = analyse_python(name, code)
        found.extend(results)

        if file_metrics:
            metrics[name] = file_metrics

    # Python quality and security tools
    if python_files:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            for name, code in python_files.items():
                Path(root, Path(name).name).write_text(
                    code,
                    encoding="utf-8",
                )

            Path(root, "pylintrc").touch()

            names = [
                f"./{Path(name).name}"
                for name in python_files
            ]

            # Pylint
            # These checks are disabled because imported repositories are
            # analyzed in a temporary directory without their full package
            # structure or installed third-party dependencies.
            results, error = run_json(
                [
                    "pylint",
                    "--rcfile=pylintrc",
                    "--output-format=json",
                    "--disable=import-error,no-name-in-module,cyclic-import",
                    *names,
                ],
                root,
            )

            if error:
                found.append(
                    finding(
                        "low",
                        "Pylint could not complete",
                        "Python files",
                        explanation=error,
                        suggestion="Check the Pylint installation.",
                    )
                )

            elif isinstance(results, list):
                for item in results:
                    severity = (
                        "high" if item.get("type") in ("error", "fatal")
                        else "medium" if item.get("type") == "warning"
                        else "low"
                    )

                    found.append(
                        finding(
                            severity,
                            item.get("message", "Code quality issue"),
                            Path(item.get("path", "")).name,
                            item.get("line"),
                            item.get("symbol", ""),
                            "Review the code and follow Python best practices.",
                        )
                    )

            # Bandit
            results, error = run_json(
                ["bandit", "-f", "json", "-q", *names],
                root,
            )

            if error:
                found.append(
                    finding(
                        "low",
                        "Bandit could not complete",
                        "Python files",
                        explanation=error,
                        suggestion="Check the Bandit installation.",
                    )
                )

            elif isinstance(results, dict):
                for item in results.get("results", []):
                    found.append(
                        finding(
                            item.get("issue_severity", "low").lower(),
                            item.get("issue_text", "Security issue"),
                            Path(item.get("filename", "")).name,
                            item.get("line_number"),
                            item.get("test_name", ""),
                            "Review this security warning carefully.",
                        )
                    )

    # JavaScript analysis using Esprima and ESLint
    for name, code in javascript_files.items():
        results, file_metrics = analyse_javascript(name, code)
        found.extend(results)

        eslint_results = analyse_eslint(name, code)
        found.extend(eslint_results)

        if file_metrics:
            metrics[name] = file_metrics

    # Java analysis
    for name, code in java_files.items():
        results, file_metrics = analyse_java(name, code)
        found.extend(results)

        if file_metrics:
            metrics[name] = file_metrics

    return found, metrics


def score(found):
    """Calculate a basic score from the detected findings."""
    cost = {
        "high": 15,
        "medium": 6,
        "low": 2,
    }

    total = sum(
        cost.get(str(item.get("severity", "low")).lower(), 2)
        for item in found
    )

    return max(0, min(100, 100 - total))
