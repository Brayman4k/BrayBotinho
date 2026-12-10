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
LIMITE = 100  # quantos nomes cada ranking completo mostra no site

from scripts.backup import load_dotenv  # noqa: E402  mesmo leitor de .env do backup

load_dotenv(__import__("pathlib").Path(ROOT) / ".env")


def write(name: str, data) -> None:
    path = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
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
            uso = next((re.sub(r"^_uso: |_$", "", p.strip()) for p in partes[1:] if p.strip().startswith("_uso:")), "")
            exemplos_txt = next((p.strip().removeprefix("exemplos: ") for p in partes[1:] if p.strip().startswith("exemplos:")), "")
            exemplos = [{"comando": c.replace(r"\|", "|"), "explica": e.replace(r"\|", "|")}
                        for c, e in re.findall(r"`([^`]+)` \((.*?)\)(?:; |$)", exemplos_txt)]
            itens.append({"nome": m.group(1), "atalhos": atalhos, "faz": partes[0].strip(), "uso": uso.replace(r"\|", "|"),
                          "exemplos": exemplos})
        if itens:
            categorias.append({"nome": nome, "descricao": descricao, "comandos": itens})
    write("comandos.json", categorias)


def rankings() -> None:
    from braybotinho.ext.database import db
    from braybotinho.models.user import UserModel
    from braybotinho.cogs import interact
    from braybotinho.services.hpapi import HOUSES

    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    write("rankings.json", {  # resumo da página inicial
        "atualizado": agora,
        "comidos": UserModel.top_cookies(5, "count"),
        "doados": UserModel.top_cookies(5, "donated"),
        "recebidos": UserModel.top_cookies(5, "received"),
        "dungeon": [[n, lvl, wins] for n, lvl, _xp, wins in UserModel.top_dungeons(5, "level")],
    })

    def com_badge(linhas: list[list]) -> list[list]:
        badges = UserModel.badges([linha[0] for linha in linhas])
        return [linha + [badges.get(linha[0], "")] for linha in linhas]

    write("ranking/cookies.json", {"atualizado": agora, **{
        tipo: com_badge([[n, total] for n, total in UserModel.top_cookies(LIMITE, coluna)])
        for tipo, coluna in (("comidos", "count"), ("doados", "donated"), ("recebidos", "received"))
    }})
    write("ranking/dungeon.json", {"atualizado": agora, **{
        tipo: com_badge([[n, lvl, wins] for n, lvl, _xp, wins in UserModel.top_dungeons(LIMITE, coluna)])
        for tipo, coluna in (("nivel", "level"), ("vitorias", "wins"))
    }})

    # %penis, %boga, %grelo e %biceps: ranking geral e de cada canal, com a mesma medida do chat
    medidas = {
        "penis": (interact.penis_length, lambda cm: ""),
        "boga": (interact.boga_diameter, lambda cm: interact.boga_rank(cm).split()[0]),
        "grelo": (interact.grelo_length, lambda cm: interact.grelo_rank(cm).rsplit(" ", 1)[0]),
        "biceps": (interact.biceps_size, lambda cm: interact.biceps_rank(cm).rsplit(" ", 1)[0]),
    }
    canais = [r["channel"] for r in db.fetchall("SELECT DISTINCT channel FROM ranking_channel_participants ORDER BY channel")]
    for kind, (medida, rotulo) in medidas.items():
        def lista(canal: str = "") -> list[list]:
            nomes = [n for n in UserModel.ranking_names(kind, canal) if n != "braybotinho"]  # o próprio bot fica de fora, como no chat
            # todos entram (a página mostra maiores e menores); desempate em ordem alfabética, como no chat
            linhas = sorted(([n, medida(n), rotulo(medida(n))] for n in nomes), key=lambda l: (-l[1], l[0]))
            return com_badge(linhas)

        por_canal = {canal: lista(canal) for canal in canais}
        write(f"ranking/{kind}.json", {"atualizado": agora, "geral": lista(), "canais": {c: l for c, l in por_canal.items() if l}})

    def casas(canal: str = "") -> dict:
        where, params = ("WHERE channel = ?", (canal,)) if canal else ("", ())
        rows = db.fetchall(f"SELECT house, COUNT(*) AS n FROM hogwarts_houses {where} GROUP BY house", params)
        contagem = {row["house"]: row["n"] for row in rows}
        return {HOUSES[h][0]: contagem.get(h, 0) for h in HOUSES}

    canais_casas = [r["channel"] for r in db.fetchall("SELECT DISTINCT channel FROM hogwarts_houses WHERE channel != '' ORDER BY channel")]
    write("ranking/casas.json", {"atualizado": agora, "geral": casas(), "canais": {c: casas(c) for c in canais_casas}})


def apoio() -> None:
    from braybotinho.ext.config import config

    write("apoio.json", {"pix": config.support_pix, "link": config.support_url})


if __name__ == "__main__":
    {"comandos": comandos, "rankings": rankings, "apoio": apoio}[sys.argv[1]]()
