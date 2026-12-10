# -*- coding: utf-8 -*-
import asyncio

from braybotinho import logger
from braybotinho.bot import BrayBotinho


async def main() -> None:
    async with BrayBotinho() as bot:
        await bot.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # o systemd para o bot com SIGINT (KillSignal=SIGINT), que chega aqui como KeyboardInterrupt
        logger.info("bot encerrado")
