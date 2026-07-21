from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests" / "postgresql_ci_nodeids.txt"
TEST_ROOTS = (
    "tests",
    "accounts/tests",
    "curriculum/tests",
    "question_bank/tests",
    "assessments/tests",
    "learning/tests",
    "tutor/tests",
)


def _dotted_name(node: ast.expr) -> str:
    if isinstance(node, ast.Call):
        return _dotted_name(node.func)
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def _has_postgresql_marker(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return any(
        _dotted_name(decorator) == "pytest.mark.postgresql" for decorator in node.decorator_list
    )


def _is_postgresql_vendor_gate(test: ast.expr) -> bool:
    for comparison in ast.walk(test):
        if not isinstance(comparison, ast.Compare) or len(comparison.ops) != 1:
            continue
        if not isinstance(comparison.ops[0], ast.NotEq):
            continue
        operands = (comparison.left, *comparison.comparators)
        has_vendor = any(
            isinstance(operand, ast.Attribute) and operand.attr == "vendor" for operand in operands
        )
        has_postgresql = any(
            isinstance(operand, ast.Constant) and operand.value == "postgresql"
            for operand in operands
        )
        if has_vendor and has_postgresql:
            return True
    return False


def _calls_pytest_skip(statements: list[ast.stmt]) -> bool:
    return any(
        isinstance(descendant, ast.Call) and _dotted_name(descendant.func) == "pytest.skip"
        for statement in statements
        for descendant in ast.walk(statement)
    )


def _vendor_gated_for_postgresql(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return any(
        isinstance(descendant, ast.If)
        and _is_postgresql_vendor_gate(descendant.test)
        and _calls_pytest_skip(descendant.body)
        for descendant in ast.walk(node)
    )


def _test_functions(
    tree: ast.Module,
) -> list[tuple[str | None, ast.FunctionDef | ast.AsyncFunctionDef]]:
    functions: list[tuple[str | None, ast.FunctionDef | ast.AsyncFunctionDef]] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            functions.append((None, node))
        elif isinstance(node, ast.ClassDef):
            functions.extend(
                (node.name, child)
                for child in node.body
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef)
            )
    return functions


def _collected_contract_sets() -> tuple[set[str], set[str]]:
    marked: set[str] = set()
    vendor_gated: set[str] = set()
    for test_root in TEST_ROOTS:
        for path in sorted((ROOT / test_root).rglob("test_*.py")):
            relative_path = path.relative_to(ROOT).as_posix()
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for class_name, function in _test_functions(tree):
                if not function.name.startswith("test_"):
                    continue
                suffix = f"{class_name}::{function.name}" if class_name else function.name
                nodeid = f"{relative_path}::{suffix}"
                if _has_postgresql_marker(function):
                    marked.add(nodeid)
                if _vendor_gated_for_postgresql(function):
                    vendor_gated.add(nodeid)
    return marked, vendor_gated


def _pytest_selected_nodeids() -> set[str]:
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-m", "postgresql"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return {line.strip() for line in completed.stdout.splitlines() if "::" in line}


def test_postgresql_ci_manifest_matches_markers_and_vendor_gates() -> None:
    manifest_nodeids = [
        line.strip() for line in MANIFEST.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    assert manifest_nodeids == sorted(set(manifest_nodeids)), (
        "PostgreSQL CI manifest must remain sorted and duplicate-free."
    )

    expected = set(manifest_nodeids)
    marked, vendor_gated = _collected_contract_sets()
    assert marked == expected, (
        "Tests marked for the bounded PostgreSQL lane must exactly match "
        "tests/postgresql_ci_nodeids.txt."
    )
    assert _pytest_selected_nodeids() == expected, (
        "Pytest's collected PostgreSQL selection must exactly match "
        "tests/postgresql_ci_nodeids.txt."
    )
    assert vendor_gated <= expected, (
        "Tests that skip unless connection.vendor is PostgreSQL must be included "
        "in the bounded PostgreSQL lane."
    )
