"""Fail CI when an MVVM layer imports something it must not (spec section 3).

Only import statements are checked (via AST, not raw text), so prose in
docstrings, comments, and strings may mention library names without
tripping the lint. Parsing the AST rather than matching regex against
source lines also means parenthesized multi-line imports are caught
correctly, regardless of which physical line the forbidden name appears on.

Rules:
- models/     : no Qt at all, no plotting libraries (matplotlib/vispy), no
                imports from viewmodels/ or views/
- viewmodels/ : QtCore only - no QtWidgets, no plotting libraries, no views/
- views/      : no sockets, no imports from models/ (mode labels come from
                the ViewModel), so a view can never reach data logic
"""
import ast
import pathlib
import re
import sys

RULES = {
    "models": [r"PySide6", r"\bviewmodels\b", r"\bviews\b", r"\bmatplotlib\b", r"\bvispy\b"],
    "viewmodels": [r"QtWidgets", r"\bviews\b", r"\bvispy\b", r"\bmatplotlib\b"],
    "views": [r"\bsocket\b", r"\bmodels\b"],
}


def _imported_names(node: ast.Import | ast.ImportFrom) -> list[str]:
    """Every module/alias name an import node references, e.g. for
    `from PySide6 import (QtCore, QtWidgets)` this returns
    ["PySide6", "QtCore", "QtWidgets"].
    """
    names = []
    if isinstance(node, ast.ImportFrom) and node.module:
        names.append(node.module)
    names.extend(alias.name for alias in node.names)
    return names


def main() -> int:
    violations = []
    for layer, patterns in RULES.items():
        for path in sorted(pathlib.Path(layer).rglob("*.py")):
            tree = ast.parse(path.read_text(), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, (ast.Import, ast.ImportFrom)):
                    continue
                for name in _imported_names(node):
                    for pattern in patterns:
                        if re.search(pattern, name):
                            violations.append(
                                f"{path}:{node.lineno}: forbidden {pattern!r}: {name}"
                            )
    if violations:
        print("MVVM boundary violations:")
        print("\n".join(violations))
        return 1
    print("MVVM boundaries clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
