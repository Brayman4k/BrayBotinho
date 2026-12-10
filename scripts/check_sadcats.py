# -*- coding: utf-8 -*-
"""Confere se as imagens do %sadcat ainda existem no Imgur e, com --prune, tira as removidas da lista.

Uso (na raiz do projeto):
    python3 scripts/check_sadcats.py           # só mostra o resultado
    python3 scripts/check_sadcats.py --prune   # remove da lista as imagens apagadas

Imagem apagada no Imgur redireciona para https://i.imgur.com/removed.png.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import aiohttp

LIST = Path(__file__).resolve().parent.parent / "braybotinho" / "data" / "sadcats.txt"


async def check(session: aiohttp.ClientSession, sem: asyncio.Semaphore, name: str) -> str:
    async with sem:
        for attempt in range(3):
            try:
                async with session.get(f"https://i.imgur.com/{name}", allow_redirects=False) as response:
                    if response.status == 429:
                        await asyncio.sleep(3 * (attempt + 1))
                        continue
                    if response.status == 200 and response.headers.get("Content-Type", "").startswith("image/"):
                        return "ok"
                    if "removed" in response.headers.get("Location", ""):
                        return "removida"
                    return f"status {response.status}"
            except Exception as error:  # rede instável: tenta de novo
                last = repr(error)
                await asyncio.sleep(1)
        return locals().get("last", "limite de requisições")


async def main(prune: bool) -> int:
    names = [line.strip() for line in LIST.read_text(encoding="utf-8").splitlines() if line.strip()]
    sem = asyncio.Semaphore(8)
    headers = {"User-Agent": "Mozilla/5.0 (link-checker)"}
    async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as session:
        results = await asyncio.gather(*(check(session, sem, name) for name in names))
    broken = [(name, result) for name, result in zip(names, results) if result != "ok"]
    print(f"{len(names)} imagens, {len(broken)} com problema")
    for name, result in broken:
        print(f"  {name}: {result}")
    removed = {name for name, result in broken if result == "removida"}
    if prune and removed:
        keep = [name for name in names if name not in removed]
        LIST.write_text("\n".join(keep) + "\n", encoding="utf-8")
        print(f"{len(removed)} removidas da lista; ficaram {len(keep)}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main("--prune" in sys.argv)))
