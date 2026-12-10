# -*- coding: utf-8 -*-
import asyncio
import signal
from contextlib import suppress

from aiohttp.web_runner import GracefulExit

from braybotinho import logger
from braybotinho.bot import BrayBotinho


async def main() -> None:
    async with BrayBotinho() as bot:
        # o systemd para o bot com SIGINT (KillSignal=SIGINT); tratando o sinal aqui, o bot fecha
        # tudo e sai com código 0, em vez de depender do KeyboardInterrupt do asyncio
        loop = asyncio.get_running_loop()
        stop = asyncio.Event()
        for sig in (signal.SIGINT, signal.SIGTERM):
            with suppress(NotImplementedError):  # no Windows fica o Ctrl+C de sempre
                loop.add_signal_handler(sig, stop.set)
        runner = asyncio.create_task(bot.start())
        waiter = asyncio.create_task(stop.wait())
        done, _ = await asyncio.wait({runner, waiter}, return_when=asyncio.FIRST_COMPLETED)
        if runner in done:
            waiter.cancel()
            runner.result()  # o bot parou sozinho: deixa o erro aparecer (o systemd reinicia)
            return
        logger.info("bot encerrado pelo sistema, desligando")
        runner.cancel()
        with suppress(asyncio.CancelledError):
            await runner


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, GracefulExit):
        # o servidor web da TwitchIO (aiohttp) também escuta o SIGINT e encerra com GracefulExit,
        # que sai com código 1; aqui ele vira uma saída normal (o bot já fechou tudo antes)
        pass
    except BaseException:
        logger.exception("o bot saiu com erro")
        raise
    logger.info("bot encerrado")
