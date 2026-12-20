# -*- coding: utf-8 -*-
"""Base dos testes: banco temporário, internet simulada e um bot de verdade com contexto falso.

- Nenhum teste acessa a internet: a fixture `http` (ligada em todos) responde no lugar dos sites e registra os pedidos.
  Um pedido para um endereço sem resposta cadastrada falha o teste, para não sair rede sem querer.
- A fixture `bot` carrega o BrayBotinho com todos os comandos, sem conectar na Twitch.
- `run(bot, "comando", ...)` chama o comando como se alguém tivesse digitado no chat e devolve as respostas.
"""
import json
import os
import random
import tempfile
from types import SimpleNamespace as NS
from typing import Any, Optional

# Precisa vir antes de importar o bot: a configuração é lida na importação.
_TMP = tempfile.mkdtemp(prefix="braybotinho-tests-")
os.environ["DATABASE_PATH"] = os.path.join(_TMP, "tests.db")
for _key, _value in {"BOT_CLIENT_ID": "x", "BOT_SECRET": "x", "BOT_ID": "1", "DEV_NICK": "dev"}.items():
    os.environ.setdefault(_key, _value)
# chaves e contatos reais do .env ficam de fora (cada teste liga o que precisar)
for _key in ("TMDB_KEY", "FOOTBALL_DATA_KEY", "BOT_CONTACT", "SUPPORT_PIX", "SUPPORT_URL", "DISCORD_WEBHOOK_URL", "WEATHER_KEY",
             "GROQ_KEY", "GEMINI_KEY", "MP_ACCESS_TOKEN", "HENRIK_KEY", "STEAM_KEY",
             "KICK_CLIENT_ID", "KICK_CLIENT_SECRET", "KICK_BOT", "KICK_CHANNELS"):
    os.environ[_key] = ""

import aiohttp  # noqa: E402
import pytest  # noqa: E402
from aiohttp import ClientResponseError  # noqa: E402

random.seed(0)

BOT_NICK = "braybotinho"


# ---------------------------------------------------------------------- #
# Internet simulada
# ---------------------------------------------------------------------- #

class FakeResponse:
    def __init__(self, *, status: int, body: Any, url: str, method: str) -> None:
        self.status = status
        self._body = body
        self.url = url
        self.method = method
        self.ok = 200 <= status < 300
        self.headers: dict = {}
        self.content_type = "application/json" if not isinstance(body, (str, bytes)) else "text/html"

    async def json(self, *args, **kwargs) -> Any:
        return json.loads(self._body) if isinstance(self._body, str) else self._body

    async def text(self, *args, **kwargs) -> str:
        return self._body if isinstance(self._body, str) else json.dumps(self._body)

    async def read(self) -> bytes:
        return (await self.text()).encode()

    def raise_for_status(self) -> None:
        if not self.ok:
            raise ClientResponseError(request_info=None, history=(), status=self.status, message="", headers=None)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> None:
        pass

    def release(self) -> None:
        pass

    async def wait_for_close(self) -> None:
        pass

    def close(self) -> None:
        pass


class FakeInternet:
    def __init__(self) -> None:
        self.routes: list[tuple[str, int, Any]] = []
        self.calls: list[NS] = []

    def add(self, url_part: str, body: Any = None, *, status: int = 200) -> None:
        """Responde `body` a qualquer pedido cujo endereço contenha `url_part` (o último cadastrado ganha)."""
        self.routes.insert(0, (url_part, status, body if body is not None else {}))

    def find(self, url: str) -> Optional[tuple[int, Any]]:
        for part, status, body in self.routes:
            if part in url:
                return status, body
        return None


@pytest.fixture(autouse=True)
def http(monkeypatch) -> FakeInternet:
    internet = FakeInternet()
    real_request = aiohttp.ClientSession._request

    async def fake_request(self, method, str_or_url, **kwargs):
        url = str(str_or_url)
        if url.startswith("http://127.0.0.1:"):  # servidores de teste locais (o painel) respondem de verdade
            return await real_request(self, method, str_or_url, **kwargs)
        params = kwargs.get("params")
        internet.calls.append(NS(method=method.lower(), url=url, params=params, json=kwargs.get("json"), headers=kwargs.get("headers")))
        found = internet.find(url)
        if found is None:
            raise AssertionError(f"pedido sem resposta simulada: {method} {url}")
        status, body = found
        response = FakeResponse(status=status, body=body, url=url, method=method)
        if self._raise_for_status:
            response.raise_for_status()
        return response

    monkeypatch.setattr(aiohttp.ClientSession, "_request", fake_request)
    return internet


# ---------------------------------------------------------------------- #
# Bot e chat simulados
# ---------------------------------------------------------------------- #

class Ctx:
    prefix = "%"

    def __init__(self, bot, *, author: str = "fulano", author_id: str = "100", channel: str = "canal", invoked_with: str = "") -> None:
        self.bot = bot
        self.author = NS(name=author, id=author_id, display_name=author, color="#FFFFFF")
        self.channel = NS(name=channel, id="1")
        self.message = NS(content="", author=self.author, channel=self.channel)
        self.user = None
        self.invoked_with = invoked_with
        self.replies: list[str] = []

    async def reply(self, content: str) -> None:
        self.replies.append(content)

    async def send(self, content: str) -> None:
        self.replies.append(content)


@pytest.fixture
async def bot():
    from braybotinho.bot import BrayBotinho
    from braybotinho.ext.config import config

    BrayBotinho.nick = property(lambda self: BOT_NICK)
    instance = BrayBotinho()
    await instance.load_modules([f"{config.cogs_path}.{cog}" for cog in config.cogs])
    yield instance
    for component in list(instance._components.values()):
        await component.component_teardown()


async def run(bot, name: str, /, *args, author: str = "fulano", author_id: str = "100", channel: str = "canal",
              user: bool = False, mod: bool = False, **kwargs) -> list[str]:
    """Roda o comando (ou atalho) `name` e devolve o que o bot respondeu. `user=True` carrega a ficha
    de quem chamou, como acontece antes de um comando de verdade."""
    command = bot.get_command(name)
    assert command is not None, f"comando inexistente: {name}"
    ctx = Ctx(bot, author=author, author_id=author_id, channel=channel, invoked_with=name)
    ctx.author.is_mod = mod
    if user:
        from braybotinho.models.user import UserModel

        ctx.user = UserModel.get_or_create(author_id, name=author)
    await command._callback(command.component, ctx, *args, **kwargs)
    return ctx.replies
