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
LIMITE = 1000  # quantos nomes cada ranking completo leva para o site (a página mostra de 25 em 25)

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
    }, "derrotas": com_badge([[n, lvl, derrotas] for n, lvl, derrotas in UserModel.top_dungeon_defeats(LIMITE)])})

    # %penis, %boga, %grelo e %biceps: ranking geral e de cada canal, com a mesma medida do chat
    medidas = {
        # a classificação vai com o emoji, como no chat
        "penis": (interact.penis_length, interact.penis_emoji),
        "boga": (interact.boga_diameter, interact.boga_rank),
        "grelo": (interact.grelo_length, interact.grelo_rank),
        "biceps": (interact.biceps_size, interact.biceps_rank),
    }
    canais = [r["channel"] for r in db.fetchall("SELECT DISTINCT channel FROM ranking_channel_participants ORDER BY channel")]
    for kind, (medida, rotulo) in medidas.items():
        if kind in interact.BASE_MEASURES:  # soma os centímetros comprados na %lojinha, como no chat
            medida = interact.with_bonuses(kind, medida)

        def lista(canal: str = "") -> list[list]:
            nomes = [n for n in UserModel.ranking_names(kind, canal) if n != "braybotinho"]  # o próprio bot fica de fora, como no chat
            # todos entram (a página mostra maiores e menores); desempate em ordem alfabética, como no chat
            linhas = sorted(([n, medida(n), rotulo(medida(n))] for n in nomes), key=lambda l: (-l[1], l[0]))
            return com_badge(linhas)

        por_canal = {canal: lista(canal) for canal in canais}
        write(f"ranking/{kind}.json", {"atualizado": agora, "geral": lista(), "canais": {c: l for c, l in por_canal.items() if l}})

    # %aura: o saldo de cada um, geral e por canal
    from braybotinho.cogs.zoeira import aura_ranking

    canais_aura = [r["channel"] for r in db.fetchall("SELECT DISTINCT channel FROM aura_channels ORDER BY channel")]
    aura_lista = lambda canal="": com_badge([[n, t] for n, t in aura_ranking(canal, limit=LIMITE) if n != "braybotinho"])
    write("ranking/aura.json", {"atualizado": agora, "geral": aura_lista(), "canais": {c: l for c in canais_aura if (l := aura_lista(c))}})

    def casas(canal: str = "") -> dict:
        where, params = ("WHERE channel = ?", (canal,)) if canal else ("", ())
        rows = db.fetchall(f"SELECT house, COUNT(*) AS n FROM hogwarts_houses {where} GROUP BY house", params)
        contagem = {row["house"]: row["n"] for row in rows}
        return {HOUSES[h][0]: contagem.get(h, 0) for h in HOUSES}

    # apoiadores: só a ordem (quem deu mais primeiro), nunca o valor
    from braybotinho.models import support

    write("ranking/apoiadores.json", {"atualizado": agora, **{
        periodo: com_badge([[nome] for nome in support.top(periodo, LIMITE)]) for periodo in support.PERIODS
    }})

    canais_casas = [r["channel"] for r in db.fetchall("SELECT DISTINCT channel FROM hogwarts_houses WHERE channel != '' ORDER BY channel")]
    write("ranking/casas.json", {"atualizado": agora, "geral": casas(), "canais": {c: casas(c) for c in canais_casas}})


def apoio() -> None:
    from braybotinho.ext.config import config

    write("apoio.json", {"pix": config.support_pix, "link": config.support_url})


def lancamentos() -> None:
    """Listas completas dos comandos de lançamentos (top 20), para as páginas /lancamentos/<tipo> do site.

    Roda de hora em hora (braybotinho-lancamentos.timer): as APIs mudam devagar e algumas têm limite de uso.
    Cada lista que falhar fica de fora, sem derrubar as outras.
    """
    import asyncio
    import logging
    from datetime import datetime, timedelta

    from braybotinho.cogs.releases import MOVIE_MIN_VOTES, PERIODS, Releases
    from braybotinho.ext.config import config
    from braybotinho.services.anilist import AniList, season_of
    from braybotinho.services.gamerpower import PLATFORMS, GamerPower
    from braybotinho.services.igdb import IGDB
    from braybotinho.services.tmdb import TMDB

    import time

    LIMITE_LISTA = 20
    ANO_INICIAL = 2000
    log = logging.getLogger("site_data")

    def item(nome, detalhe="", link="", steam=""):
        dados = {"nome": nome, "detalhe": detalhe, "link": link}
        if steam:
            dados["steam"] = steam
        return dados

    def jogo(j, detalhe):
        # o nome leva direto à loja (Steam, Epic, GOG, PlayStation, Xbox ou Nintendo); sem loja, à página do IGDB
        loja, url = IGDB.store(j)
        dados = item(j["name"], detalhe, url or j.get("url", ""))
        if loja:
            dados["loja_nome"] = loja
        return dados

    async def anos(tentar, igdb, tmdb, anilist, agora) -> None:
        """Tops de cada ano (de ANO_INICIAL até o ano passado), para a escolha de ano na página.

        Um ano que já passou quase não muda: cada arquivo só é refeito depois de uma semana,
        e as consultas vão devagar para respeitar o limite de cada API.
        """
        from datetime import date

        pasta = os.path.join(ROOT, "site", "data", "lancamentos", "anos")
        os.makedirs(pasta, exist_ok=True)
        ano_atual = Releases.now().year
        filme_link = "https://www.themoviedb.org/movie/{}"
        for ano in range(ano_atual - 1, ANO_INICIAL - 1, -1):
            for kind, pausa in (("topjogos", 0.3), ("topfilmes", 0.3), ("animes", 2.5)):
                arquivo = os.path.join(pasta, f"{kind}-{ano}.json")
                if os.path.exists(arquivo) and time.time() - os.path.getmtime(arquivo) < 7 * 86400:
                    continue
                if kind == "topjogos":
                    inicio, fim = datetime(ano, 1, 1, tzinfo=Releases.now().tzinfo), datetime(ano + 1, 1, 1, tzinfo=Releases.now().tzinfo)
                    jogos = await tentar(f"topjogos {ano}", igdb.top_rated(start=int(inicio.timestamp()), end=int(fim.timestamp()), min_ratings=30, limit=LIMITE_LISTA))
                    itens = None if jogos is None else [jogo(j, f"nota {round(j['total_rating'])}") for j in jogos]
                elif kind == "topfilmes":
                    if not config.tmdb_key:
                        continue
                    filmes = await tentar(f"topfilmes {ano}", tmdb.top_rated(start=date(ano, 1, 1), end=date(ano, 12, 31), min_votes=1000, limit=LIMITE_LISTA))
                    itens = None if filmes is None else [item(f["title"], f"nota {f['vote_average']:.1f}", filme_link.format(f["id"])) for f in filmes]
                else:
                    animes = await tentar(f"animes {ano}", anilist.top(year=ano, min_popularity=5000, limit=LIMITE_LISTA))
                    itens = None if animes is None else [item(Releases.anime_title(a), f"nota {a['averageScore']}", a.get("siteUrl", "")) for a in animes]
                if itens:
                    write(f"lancamentos/anos/{kind}-{ano}.json", {"atualizado": agora, "ano": ano, "itens": itens})
                await asyncio.sleep(pausa)

    async def coletar() -> None:
        igdb, tmdb = IGDB(client_id=config.client_id, secret=config.secret), TMDB(key=config.tmdb_key)
        gamerpower, anilist = GamerPower(), AniList()
        agora = datetime.now().strftime("%Y-%m-%dT%H:%M")

        async def tentar(nome, coro):
            try:
                return await coro
            except Exception as erro:  # uma API fora do ar não derruba as outras listas
                log.warning(f"lançamentos: {nome} falhou ({type(erro).__name__}: {erro})")
                return None

        try:
            # jogos da semana (e da próxima)
            listas = {}
            for chave, offset in (("esta", 0), ("proxima", 1)):
                inicio, fim = Releases.this_week(offset=offset)
                jogos = await tentar(f"jogos {chave}", igdb.releases(start=int(inicio.timestamp()), end=int(fim.timestamp()), limit=LIMITE_LISTA))
                if jogos is not None:
                    listas[chave] = [jogo(j, Releases.day(j["first_release_date"])) for j in jogos]
            if listas:
                write("lancamentos/jogos.json", {"atualizado": agora, "listas": listas})

            # jogos mais bem avaliados
            listas = {}
            for periodo, (_, minimo) in PERIODS.items():
                inicio, fim = Releases.period(periodo)
                jogos = await tentar(f"topjogos {periodo}", igdb.top_rated(start=int(inicio.timestamp()), end=int(fim.timestamp()), min_ratings=minimo, limit=LIMITE_LISTA))
                if jogos is not None:
                    listas[periodo] = [jogo(j, f"nota {round(j['total_rating'])}") for j in jogos]
            if listas:
                write("lancamentos/topjogos.json", {"atualizado": agora, "listas": listas})

            if config.tmdb_key:
                filme_link = "https://www.themoviedb.org/movie/{}"
                listas = {}
                for chave, offset in (("esta", 0), ("proxima", 1)):
                    inicio, fim = Releases.this_week(offset=offset)
                    filmes = await tentar(f"filmes {chave}", tmdb.releases(start=inicio.date(), end=(fim - timedelta(days=1)).date(), limit=LIMITE_LISTA))
                    if filmes is not None:
                        listas[chave] = [item(f["title"], Releases.movie_day(f.get("release_date")), filme_link.format(f["id"])) for f in filmes]
                if listas:
                    write("lancamentos/filmes.json", {"atualizado": agora, "listas": listas})

                listas = {}
                for periodo in PERIODS:
                    inicio, fim = Releases.period(periodo)
                    filmes = await tentar(f"topfilmes {periodo}", tmdb.top_rated(start=inicio.date(), end=fim.date(), min_votes=MOVIE_MIN_VOTES[periodo], limit=LIMITE_LISTA))
                    if filmes is not None:
                        listas[periodo] = [item(f["title"], f"nota {f['vote_average']:.1f}", filme_link.format(f["id"])) for f in filmes]
                if listas:
                    write("lancamentos/topfilmes.json", {"atualizado": agora, "listas": listas})

            # jogos de graça, por loja: do mais caro para o mais barato (preço original em reais), com as
            # categorias; o chat continua com os mais populares
            from braybotinho.services.gameinfo import GameInfo

            info = GameInfo(igdb=igdb)

            async def gratis(j: dict, mostrar_loja: bool) -> dict:
                nome, loja = GamerPower.split_title(j.get("title", "?"))
                valor = j.get("worth") or ""
                usd = float(valor[1:]) if re.fullmatch(r"\$\d+(\.\d+)?", valor) else 0.0
                # o link vai direto para a loja onde o jogo está de graça (o GamerPower só redireciona)
                link = await info.store_url(j.get("open_giveaway_url", ""))
                extra = await info.info(nome, usd, link)
                fim = j.get("end_date") or ""
                dados = item(nome, "", link)
                dados.update({
                    "loja": loja if mostrar_loja else "",
                    "preco": extra["reais"] or (f"US$ {usd:.2f}".replace(".", ",") if usd else ""),
                    "valor": extra["valor"] or usd,
                    "categorias": extra["categorias"],
                    "ate": f"{fim[8:10]}/{fim[5:7]}" if fim[:4].isdigit() else "",
                    "imagem": j.get("thumbnail", "") if str(j.get("thumbnail", "")).startswith("https://") else "",
                })
                return dados

            listas = {}
            try:
                for plataforma in ("", "steam", "epic", "gog", "itch", "celular", "console"):
                    consulta, _ = PLATFORMS[plataforma]
                    jogos = await tentar(f"gratis {plataforma or 'lojas'}", gamerpower.giveaways(consulta, limit=100))
                    if jogos is not None:
                        unica = plataforma in ("steam", "epic", "gog", "itch")
                        itens = [await gratis(j, not unica) for j in jogos]
                        lista = sorted(itens, key=lambda i: (-i["valor"], i["nome"].lower()))
                        listas[plataforma or "lojas"] = lista[:LIMITE_LISTA]
            finally:
                await info.close()
            if listas:
                write("lancamentos/gratis.json", {"atualizado": agora, "listas": listas})

            # animes mais bem avaliados
            hoje = Releases.now()
            listas = {}
            for periodo, kwargs in (
                ("temporada", {"season": season_of(hoje.month), "year": hoje.year, "min_popularity": 1000}),
                ("ano", {"year": hoje.year, "min_popularity": 5000}),
                ("geral", {"min_popularity": 50000}),
            ):
                animes = await tentar(f"animes {periodo}", anilist.top(**kwargs, limit=LIMITE_LISTA))
                if animes is not None:
                    listas[periodo] = [item(Releases.anime_title(a), f"nota {a['averageScore']}", a.get("siteUrl", "")) for a in animes]
            if listas:
                write("lancamentos/animes.json", {"atualizado": agora, "listas": listas})

            await anos(tentar, igdb, tmdb, anilist, agora)
        finally:
            for api in (igdb, tmdb, gamerpower, anilist):
                await api.close()

    asyncio.run(coletar())


def canais() -> None:
    """Os canais que usam o bot, com foto e número de seguidores (da Twitch), do maior para o menor."""
    import asyncio

    from aiohttp import ClientSession

    from braybotinho.ext.config import config
    from braybotinho.ext.database import db
    from braybotinho.services.igdb import IGDB

    # roda junto dos rankings, a cada 5 minutos, mas só pergunta à Twitch uma vez por hora
    arquivo = os.path.join(OUT, "canais.json")
    if os.path.exists(arquivo) and datetime.now().timestamp() - os.path.getmtime(arquivo) < 55 * 60 and "--agora" not in sys.argv:
        return

    linhas = db.fetchall("SELECT id, name FROM channels WHERE online = 1")
    ids = [r["id"] for r in linhas if str(r["id"]) != str(config.bot_id)]  # sem o canal do próprio bot

    async def buscar() -> list[dict]:
        async with ClientSession() as session:
            twitch = IGDB(client_id=config.client_id, secret=config.secret, session=session)  # o mesmo token de aplicativo

            async def helix(caminho: str, params) -> dict:
                for renovar in (False, True):
                    headers = {"Client-ID": config.client_id, "Authorization": f"Bearer {await twitch.get_token(renew=renovar)}"}
                    async with session.get(f"https://api.twitch.tv/helix/{caminho}", params=params, headers=headers) as r:
                        if r.status == 401 and not renovar:
                            continue
                        r.raise_for_status()
                        return await r.json()
                return {}

            canais = []
            for inicio in range(0, len(ids), 100):
                usuarios = (await helix("users", [("id", i) for i in ids[inicio:inicio + 100]])).get("data", [])
                for u in usuarios:
                    seguidores = (await helix("channels/followers", {"broadcaster_id": u["id"], "first": 1})).get("total", 0)
                    canais.append({
                        "nome": u["display_name"] or u["login"],
                        "login": u["login"],
                        "foto": (u.get("profile_image_url") or "").replace("300x300", "70x70"),
                        "seguidores": seguidores,
                    })
            return canais

    canais = asyncio.run(buscar())
    canais.sort(key=lambda c: (-c["seguidores"], c["login"]))
    write("canais.json", {"atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "canais": canais})
    print(f"canais: ok ({len(canais)})")


def fortnite() -> None:
    """A loja do Fortnite de hoje, para a página /fortnite (roda junto das listas de lançamentos)."""
    import asyncio
    from datetime import datetime

    from braybotinho.services.fortnite import Fortnite

    async def coletar():
        api = Fortnite()
        try:
            return await api.shop()
        finally:
            await api.close()

    dia, ofertas = asyncio.run(coletar())
    if ofertas:  # com a API fora do ar, a página continua com a última loja
        ofertas.sort(key=lambda o: -o["ordem"])
        for o in ofertas:
            del o["ordem"]
        write("fortnite.json", {"atualizado": datetime.now().strftime("%Y-%m-%dT%H:%M"), "dia": dia, "itens": ofertas})


if __name__ == "__main__":
    {"comandos": comandos, "rankings": rankings, "apoio": apoio, "lancamentos": lancamentos, "fortnite": fortnite, "canais": canais}[sys.argv[1]]()
