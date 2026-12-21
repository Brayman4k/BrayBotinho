# -*- coding: utf-8 -*-
"""Acha no código os textos que passam pelo tr() (usado por test_i18n.py)."""
import ast
import glob


def literal_calls() -> dict[str, set[str]]:
    """{texto em português: nomes dos valores passados} de todos os tr("...") do código."""
    found: dict[str, set[str]] = {}
    for path in glob.glob("braybotinho/**/*.py", recursive=True):
        with open(path, encoding="utf-8") as file:
            tree = ast.parse(file.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr" and node.args:
                text = node.args[0]
                if isinstance(text, ast.Constant) and isinstance(text.value, str):
                    values = {keyword.arg for keyword in node.keywords}
                    found[text.value] = found.get(text.value, values) & values  # só o que existe em todos os usos
    return found
