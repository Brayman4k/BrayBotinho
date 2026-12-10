# -*- coding: utf-8 -*-
"""Gera o MEMES.md com todos os modelos do Memegen e os apelidos em português do %meme.

Uso: python scripts/memes.py
Não importa o pacote `braybotinho` (lê os apelidos direto do arquivo), então não precisa das variáveis da Twitch.
"""
import ast
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVICE = ROOT / "braybotinho" / "services" / "memegen.py"


def constants() -> tuple[dict, list]:
    tree = ast.parse(SERVICE.read_text(encoding="utf-8"))
    values = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("ALIASES", "POPULAR")
    }
    return values["ALIASES"], values["POPULAR"]


def main() -> None:
    request = urllib.request.Request("https://api.memegen.link/templates/", headers={"User-Agent": "BrayBotinho/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        templates = json.load(response)
    aliases, popular = constants()
    by_template: dict[str, list[str]] = {}
    for alias, template in aliases.items():
        if alias != template:
            by_template.setdefault(template, []).append(alias)

    def row(item: dict) -> str:
        names = ", ".join(f"`{alias}`" for alias in sorted(by_template.get(item["id"], [])))
        name = item["name"].replace("|", "/")
        return f"| `{item['id']}` | {name} | {item.get('lines', 2)} | {names} | [ver]({item['blank']}) |"

    header = "| Modelo | Nome | Linhas | Apelidos | Imagem |\n|---|---|---|---|---|"
    ids = {item["id"]: item for item in templates}
    lines = [
        "# 🖼️ Modelos do %meme",
        "",
        "Use `%meme <modelo> <texto de cima> / <texto de baixo>`. O `/` (ou o `|`) separa as linhas de texto.",
        "Dá para usar o nome do modelo ou um dos apelidos em português.",
        "",
        "Exemplo: `%meme gb criar um meme no photoshop / criar um meme no canva / criar um meme no paint / criar um meme no chat do braya`",
        "",
        '<img src="docs/img/meme-exemplo.jpg" alt="Meme do cérebro em 4 níveis feito com o %meme" width="300">',
        "",
        f"Os modelos vêm do [Memegen](https://memegen.link/) ({len(templates)} no total). "
        "Também há uma galeria com exemplos em https://api.memegen.link/examples.",
        "",
        "Arquivo gerado por `scripts/memes.py`.",
        "",
        "## Mais usados",
        "",
        header,
        *(row(ids[template]) for template in popular if template in ids),
        "",
        "## Todos os modelos",
        "",
        header,
        *(row(item) for item in sorted(templates, key=lambda item: item["name"].lower())),
        "",
    ]
    (ROOT / "MEMES.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(templates)} modelos")


if __name__ == "__main__":
    main()
