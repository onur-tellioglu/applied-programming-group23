"""Fail CI when an MVVM layer imports something it must not (spec section 3).

Only import statements are checked (via AST, not raw text), so prose in
docstrings, comments, and strings may mention library names without
tripping the lint. Parsing the AST rather than matching regex against
source lines also means parenthesized multi-line imports are caught
correctly, regardless of which physical line the forbidden name appears on.

Rules:
- models/     : no Qt at all, no plotting libraries (matplotlib/vispy), no
                imports from viewmodels/ or views/
- viewmodels/ : QtCore only - every other PySide6 submodule (QtWidgets,
                QtGui, QtNetwork, ...) is forbidden, as is a bare
                `import PySide6` (it exposes all submodules), the `socket`
                module (transport lives in models/), plotting libraries,
                and views/
- views/      : no sockets, no imports from models/ (mode labels come from
                the ViewModel), so a view can never reach data logic
"""
import ast
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

RULES = {
    "models": [r"PySide6", r"\bviewmodels\b", r"\bviews\b", r"\bmatplotlib\b", r"\bvispy\b"],
    # PySide6 is allowed only as `... PySide6.QtCore ...`; the negative
    # lookahead flags every other submodule and a bare `import PySide6`.
    "viewmodels": [
        r"PySide6(?!\.QtCore\b)",
        r"\bsocket\b",
        r"\bviews\b",
        r"\bvispy\b",
        r"\bmatplotlib\b",
    ],
    "views": [r"\bsocket\b", r"\bmodels\b"],
}


def _imported_names(node: ast.Import | ast.ImportFrom) -> list[str]:
    """Every fully qualified name an import node references, e.g. for
    `from PySide6 import (QtCore, QtWidgets)` this returns
    ["PySide6.QtCore", "PySide6.QtWidgets"].

    Joining the module and alias parts matters for submodule-level rules:
    `from PySide6 import QtGui` must be seen as "PySide6.QtGui" (a
    violation in viewmodels/), while `from PySide6 import QtCore` must
    not be flagged just because the bare string "PySide6" appears.
    Relative imports (`from . import x`) have no module and yield only
    the alias names.
    """
    if isinstance(node, ast.ImportFrom) and node.module:
        return [f"{node.module}.{alias.name}" for alias in node.names]
    return [alias.name for alias in node.names]


def main() -> int:
    """Scan every layer for forbidden imports; return a process exit code."""
    violations = []
    for layer, patterns in RULES.items():
        layer_dir = REPO_ROOT / layer
        if not layer_dir.is_dir():
            print(f"error: layer directory not found: {layer_dir}")
            return 1
        for path in sorted(layer_dir.rglob("*.py")):
            relative_path = path.relative_to(REPO_ROOT)
            try:
                tree = ast.parse(path.read_text(), filename=str(relative_path))
            except SyntaxError as exc:
                violations.append(
                    f"{relative_path}:{exc.lineno}: syntax error prevents boundary check"
                )
                continue
            for node in ast.walk(tree):
                if not isinstance(node, (ast.Import, ast.ImportFrom)):
                    continue
                for name in _imported_names(node):
                    for pattern in patterns:
                        if re.search(pattern, name):
                            violations.append(
                                f"{relative_path}:{node.lineno}: forbidden {pattern!r}: {name}"
                            )
    if violations:
        print("MVVM boundary violations:")
        print("\n".join(violations))
        return 1
    print("MVVM boundaries clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
