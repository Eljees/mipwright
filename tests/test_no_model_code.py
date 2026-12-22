"""Core code never names a model, an output format or a model's variables: those live in model
packages (AGENTS.md: never branch on a model in core). Docstrings may use models as examples."""

import ast
import re
from pathlib import Path

import pytest

SRC = Path(__file__).parents[1] / "src" / "mipwright"
FORBIDDEN = re.compile(r"awi|oifs|openifs|xios|fesom|recom|icon|nemo|time_counter", re.IGNORECASE)


def _docstrings(tree: ast.AST) -> set[int]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                found.add(id(body[0].value))
    return found


def _code_words(path: Path) -> list[str]:
    tree = ast.parse(path.read_text())
    skip = _docstrings(tree)
    words = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            words.append(node.id)
        elif isinstance(node, ast.Attribute):
            words.append(node.attr)
        elif (
            isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip
        ):
            words.append(node.value)
    return words


@pytest.mark.parametrize("path", sorted(SRC.rglob("*.py")), ids=lambda p: str(p.relative_to(SRC)))
def test_core_code_names_no_model(path):
    assert [w for w in _code_words(path) if FORBIDDEN.search(w)] == []


def test_the_test_would_catch_one():
    assert FORBIDDEN.search("rename time_counter for the xios files")
