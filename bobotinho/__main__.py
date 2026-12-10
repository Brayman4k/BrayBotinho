# -*- coding: utf-8 -*-
import asyncio

from bobotinho import logger
from bobotinho.bot import Bobotinho


async def main() -> None:
    async with Bobotinho() as bot:
        await bot.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.warning("bot encerrado pelo teclado")
