# -*- coding: utf-8 -*-
"""Relatório de visitas do site, a partir do registro de acessos do Caddy (sem cookies, IP cortado).

No servidor:  sudo /opt/braybotinho/.venv/bin/python scripts/visitas.py [dias]
(padrão: os últimos 30 dias). Lê /var/log/caddy/acesso.log e os arquivos já girados.
"""
import glob
import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

LOGS = "/var/log/caddy/acesso*.log*"
NOSSO = ("braybotinho.com.br", "www.braybotinho.com.br")
# robôs e ferramentas: não contam como visita
ROBO = re.compile(r"bot|crawl|spider|slurp|curl|wget|python|aiohttp|go-http|java/|headless|preview|monitor|scan|facebookexternalhit|embed", re.I)
FUSO = timezone(timedelta(hours=-3))  # Brasília


def linhas():
    for caminho in sorted(glob.glob(LOGS)):
        abrir = gzip.open if caminho.endswith(".gz") else open
        with abrir(caminho, "rt", encoding="utf-8", errors="replace") as arquivo:
            for linha in arquivo:
                try:
                    yield json.loads(linha)
                except ValueError:
                    continue


def pagina(caminho: str) -> str | None:
    """O nome da página de um pedido, ou None se não for uma página (arquivos, dados, imagens)."""
    caminho = caminho.split("?")[0].rstrip("/") or "/"
    if caminho.startswith(("/data/", "/img/")) or re.search(r"\.(css|js|png|jpe?g|svg|ico|webp|woff2?|json|txt|xml|map)$", caminho):
        return None
    caminho = caminho.removesuffix(".html")
    return "/" if caminho in ("", "/index") else caminho


def aba(caminho: str) -> str | None:
    """Abas trocadas dentro da página (lançamentos, rankings, anos): contadas pelo arquivo de dados pedido."""
    m = re.match(r"^/data/(lancamentos(?:/anos)?|ranking)/([\w-]+)\.json", caminho)
    return f"{m[1]}/{m[2]}" if m else None


def main() -> None:
    dias = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    desde = datetime.now(FUSO) - timedelta(days=dias)
    paginas, abas, origens, por_dia = Counter(), Counter(), Counter(), Counter()
    visitantes, visitantes_dia = set(), defaultdict(set)
    primeiro = ultimo = None
    for d in linhas():
        quando = datetime.fromtimestamp(d.get("ts", 0), FUSO)
        if quando < desde:
            continue
        r = d.get("request") or {}
        cabecalhos = r.get("headers") or {}
        agente = (cabecalhos.get("User-Agent") or [""])[0]
        if r.get("method") != "GET" or d.get("status") not in (200, 304) or not agente or ROBO.search(agente):
            continue
        uri = r.get("uri", "")
        quem = hashlib.sha256(f"{r.get('remote_ip')}|{agente}".encode()).hexdigest()[:16]
        nome_aba = aba(uri)
        if nome_aba:
            abas[nome_aba] += 1
        nome = pagina(uri)
        if not nome:
            continue
        primeiro, ultimo = primeiro or quando, quando
        dia = quando.strftime("%d/%m")
        paginas[nome] += 1
        por_dia[dia] += 1
        visitantes.add(quem)
        visitantes_dia[dia].add(quem)
        origem = urlsplit((cabecalhos.get("Referer") or [""])[0]).hostname or ""
        if origem not in NOSSO:
            origens[origem.removeprefix("www.") or "(direto ou app)"] += 1

    if not paginas:
        print(f"Nenhuma visita registrada nos últimos {dias} dias.")
        return
    total = sum(paginas.values())
    print(f"Visitas de {primeiro:%d/%m %H:%M} a {ultimo:%d/%m %H:%M} (últimos {dias} dias, sem robôs)")
    print(f"  {total} páginas abertas, por cerca de {len(visitantes)} pessoas diferentes")
    media = total / max(1, len(por_dia))
    print(f"  média de {media:.0f} páginas por dia com visita\n")
    print("Páginas mais abertas:")
    for nome, n in paginas.most_common(15):
        print(f"  {n:6}  {nome}")
    if abas:
        print("\nAbas vistas dentro das páginas (cada lista baixada):")
        for nome, n in abas.most_common(15):
            print(f"  {n:6}  {nome}")
    print("\nDe onde vieram:")
    for nome, n in origens.most_common(10):
        print(f"  {n:6}  {nome}")
    print("\nPor dia (páginas / pessoas):")
    for dia in sorted(por_dia, key=lambda d: (d[3:], d[:2]))[-31:]:
        print(f"  {dia}  {por_dia[dia]:5} / {len(visitantes_dia[dia])}")


if __name__ == "__main__":
    main()
