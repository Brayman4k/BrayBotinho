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
        logger.warning("bot encerrado pelo teclado")
