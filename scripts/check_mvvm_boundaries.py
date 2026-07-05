"""Fail CI when an MVVM layer imports something it must not (spec section 3).

Only IMPORT LINES are checked, so prose in docstrings and comments may
mention library names without tripping the lint.

Rules:
- models/     : no Qt at all, no imports from viewmodels/ or views/
- viewmodels/ : QtCore only - no QtWidgets, no plotting libraries, no views/
- views/      : no sockets, no imports from models/ (mode labels come from
                the ViewModel), so a view can never reach data logic
"""
import pathlib
import re
import sys

IMPORT_LINE = re.compile(r"^\s*(import|from)\s")

RULES = {
    "models": [r"PySide6", r"\bviewmodels\b", r"\bviews\b"],
    "viewmodels": [r"QtWidgets", r"\bviews\b", r"\bvispy\b", r"\bmatplotlib\b"],
    "views": [r"\bsocket\b", r"\bmodels\b"],
}


def main() -> int:
    violations = []
    for layer, patterns in RULES.items():
        for path in sorted(pathlib.Path(layer).rglob("*.py")):
            for line_number, line in enumerate(path.read_text().splitlines(), start=1):
                if not IMPORT_LINE.match(line):
                    continue
                for pattern in patterns:
                    if re.search(pattern, line):
                        violations.append(
                            f"{path}:{line_number}: forbidden {pattern!r}: {line.strip()}"
                        )
    if violations:
        print("MVVM boundary violations:")
        print("\n".join(violations))
        return 1
    print("MVVM boundaries clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
