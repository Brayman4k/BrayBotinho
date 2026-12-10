# -*- coding: utf-8 -*-
"""Gera o COMANDOS.md a partir das cogs (categorias, atalhos, descrições e modo de uso).

Uso: python scripts/comandos_md.py   (depois, python scripts/site_data.py comandos para o site)
"""
import ast
import glob
import importlib
import os
import sys
import unicodedata
from pathlib import Path

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from scripts.backup import load_dotenv  # noqa: E402 (o config do bot lê o .env)

load_dotenv(Path(ROOT) / ".env")
HEAD = (
    "# Comandos do BrayBotinho\n\n"
    "Prefixo: `%`. No chat, `%help <comando>` explica um comando e `%help <categoria>` lista os de uma categoria.\n"
)


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def literal(decorator):
    return ast.literal_eval(decorator.args[0]) if decorator.args else None


def categories():
    for path in glob.glob(os.path.join(ROOT, "braybotinho", "cogs", "*.py")):
        tree = ast.parse(open(path, encoding="utf-8").read())
        for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
            doc = ast.get_docstring(cls) or ""
            title, _, description = doc.partition("\n\n")
            commands = []
            for fn in cls.body:
                if not isinstance(fn, ast.AsyncFunctionDef):
                    continue
                decs = {getattr(d.func, "id", ""): d for d in fn.decorator_list if isinstance(d, ast.Call)}
                if "command" not in decs:
                    continue
                aliases = []
                for kw in decs["command"].keywords:
                    if kw.arg == "aliases":
                        try:
                            aliases = ast.literal_eval(kw.value)
                        except ValueError:  # lista montada em código (ex.: os atalhos do %afk): lê do comando pronto
                            module = importlib.import_module(f"braybotinho.cogs.{os.path.basename(path)[:-3]}")
                            aliases = list(getattr(getattr(module, cls.name), fn.name).aliases)
                    if kw.arg == "name":
                        fn_name = ast.literal_eval(kw.value)
                name = locals().pop("fn_name", fn.name)
                examples = [ast.literal_eval(arg) for arg in decs["examples"].args] if "examples" in decs else []
                commands.append((name, sorted(aliases, key=plain), literal(decs["helper"]) if "helper" in decs else "",
                                 literal(decs["usage"]) if "usage" in decs else "", examples))
            if commands and not title.startswith("_"):  # categorias com "_" (comandos do dono) ficam de fora
                yield title.strip(), " ".join(description.split()), sorted(commands, key=lambda c: plain(c[0]))


def main():
    text = HEAD
    for title, description, commands in sorted(categories(), key=lambda c: plain(c[0])):
        text += f"\n## {title}\n\n{description}\n\n| Comando | Atalhos | O que faz |\n|---|---|---|\n"
        for name, aliases, helper, usage, examples in commands:
            atalhos = ", ".join(f"`%{a}`" for a in aliases) or "-"
            faz = helper
            if usage:
                faz += f" <br>_uso: {usage.removeprefix('para usar: ')}_"
            if examples:
                faz += " <br>exemplos: " + "; ".join(f"`{ex}` ({what})" for ex, what in examples)
            text += f"| `%{name}` | {atalhos} | {faz.replace('|', chr(92) + '|')} |\n"
    open(os.path.join(ROOT, "COMANDOS.md"), "w", encoding="utf-8", newline="\n").write(text)


if __name__ == "__main__":
    main()
