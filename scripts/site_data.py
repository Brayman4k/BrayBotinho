# -*- coding: utf-8 -*-
"""Gera os dados do site (pasta site/data).

    python scripts/site_data.py comandos   -> site/data/comandos.json (a partir do COMANDOS.md, vai pro git)
    python scripts/site_data.py rankings   -> site/data/rankings.json (do banco, roda no servidor)
    python scripts/site_data.py apoio      -> site/data/apoio.json (do .env, roda no servidor)
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "site", "data")

from scripts.backup import load_dotenv  # noqa: E402  mesmo leitor de .env do backup

load_dotenv(__import__("pathlib").Path(ROOT) / ".env")


def write(name: str, data) -> None:
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)  # troca de uma vez, o site nunca lê um arquivo pela metade
    print(f"{path}: ok")


def comandos() -> None:
    with open(os.path.join(ROOT, "COMANDOS.md"), encoding="utf-8") as f:
        text = f.read()
    categorias = []
    for bloco in re.split(r"^## ", text, flags=re.M)[1:]:
        linhas = bloco.strip().splitlines()
        nome = linhas[0].strip()
        descricao = next((l.strip() for l in linhas[1:] if l.strip() and not l.startswith("|")), "")
        itens = []
        for linha in linhas:
            m = re.match(r"^\| `%([^`]+)` \| (.*?) \| (.*) \|$", linha)
            if not m:
                continue
            atalhos = re.findall(r"`%([^`]+)`", m.group(2))
            partes = m.group(3).split("<br>")
            uso = re.sub(r"^_uso: |_$", "", partes[1].strip()) if len(partes) > 1 else ""
            itens.append({"nome": m.group(1), "atalhos": atalhos, "faz": partes[0].strip(), "uso": uso.replace(r"\|", "|")})
        if itens:
            categorias.append({"nome": nome, "descricao": descricao, "comandos": itens})
    write("comandos.json", categorias)


def rankings() -> None:
    from braybotinho.models.user import UserModel

    data = {
        "atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "comidos": UserModel.top_cookies(5, "count"),
        "doados": UserModel.top_cookies(5, "donated"),
        "recebidos": UserModel.top_cookies(5, "received"),
        "dungeon": [[n, lvl, wins] for n, lvl, _xp, wins in UserModel.top_dungeons(5, "level")],
    }
    write("rankings.json", data)


def apoio() -> None:
    from braybotinho.ext.config import config

    write("apoio.json", {"pix": config.support_pix, "link": config.support_url})


if __name__ == "__main__":
    {"comandos": comandos, "rankings": rankings, "apoio": apoio}[sys.argv[1]]()
