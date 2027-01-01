#!/usr/bin/env python3
"""Inspecte les imports de src/ et tests/ pour aider à maintenir pyproject.toml."""

from __future__ import annotations

import ast
import pathlib
import sys
import tomllib

STDLIB = set(getattr(sys, "stdlib_module_names", ()))
LOCAL_PKGS = {"evse_hybrid_assistant", "tests", "scripts"}


def collect_imports(roots: tuple[str, ...]) -> set[str]:
    found: set[str] = set()
    for root in roots:
        root_path = pathlib.Path(root)
        if not root_path.exists():
            continue
        for path in root_path.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        found.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module:
                    found.add(node.module.split(".")[0])
    return {m for m in found if m not in STDLIB and m not in LOCAL_PKGS}


def main() -> int:
    pyproject_path = pathlib.Path("pyproject.toml")
    if not pyproject_path.exists():
        print("pyproject.toml introuvable.", file=sys.stderr)
        return 1

    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    project = data.get("project", {})
    deps = project.get("dependencies", [])
    opt_deps = project.get("optional-dependencies", {})

    declared = set()
    for item in deps + [x for group in opt_deps.values() for x in group]:
        pkg = item.split("[", 1)[0]
        for sep in (">=", "<=", "==", "~=", "!=", ">", "<", ";"):
            pkg = pkg.split(sep, 1)[0]
        declared.add(pkg.strip().lower().replace("-", "_"))

    imported = {m.lower().replace("-", "_") for m in collect_imports(("src", "tests"))}

    print("Imports tiers détectés dans src/ et tests/ :")
    for pkg in sorted(imported):
        mark = "OK" if pkg in declared else "MANQUANT?"
        print(f"  - {pkg:<22} [{mark}]")

    missing = sorted(imported - declared)
    if missing:
        print("\nÀ vérifier / ajouter dans pyproject.toml :", ", ".join(missing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
