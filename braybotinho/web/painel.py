# -*- coding: utf-8 -*-
"""Painel do streamer no site: login com a Twitch e as configurações do bot no próprio canal.

Roda dentro do processo do bot (um servidor aiohttp só em 127.0.0.1, atrás do Caddy), para que uma mudança feita
no painel valha na hora no chat. Não é preciso entrar no painel para usar o bot: ele só libera funções extras
(%topbits e %topsubgifts) e permite mudar as configurações sem comandos.

Rotas (o Caddy manda /painel/entrar, /painel/callback, /painel/sair e /painel/api/* para cá):
- GET  /painel/entrar          leva para a autorização da Twitch
- GET  /painel/callback        volta da Twitch: guarda o token do streamer e abre a sessão
- POST /painel/sair            fecha a sessão (com {"desconectar": true}, também apaga o token e o revoga na Twitch)
- GET  /painel/api/eu          quem está logado, o canal e os comandos
- POST /painel/api/ligado      {"ligado": bool}: liga ou pausa o bot no canal (o mesmo do %start e %stop)
- POST /painel/api/comando     {"comando": str, "ativo": bool}: o mesmo do %enable e %disable
- GET  /painel/api/bits        ?periodo=day|week|month|year|all: quem mais deu bits
- GET  /painel/api/presentes   quem presenteou os subs ativos
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
from urllib.parse import urlencode

from aiohttp import ClientSession, web

from braybotinho import config, logger
from braybotinho.cogs.canal import PAINEL_SCOPES, BITS_PERIOD_NAMES, NotAuthorized, top_bits, top_gifters

SESSION_COOKIE = "painel"
STATE_COOKIE = "painel_estado"
SESSION_SECONDS = 30 * 24 * 60 * 60


def sign(data: dict, secret: str) -> str:
    body = base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")
    mac = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{mac}"


def unsign(value: str, secret: str) -> dict | None:
    try:
        body, mac = value.rsplit(".", 1)
        expected = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(mac, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        return data if data.get("exp", 0) > time.time() else None
    except Exception:
        return None


class Painel:
    def __init__(self, bot, *, secret: str, site_url: str, port: int) -> None:
        self.bot = bot
        self.secret = secret
        self.site = site_url.rstrip("/")
        self.port = port
        self.redirect_uri = f"{self.site}/painel/callback"
        self.runner: web.AppRunner | None = None
        app = web.Application()
        app.add_routes([
            web.get("/painel/entrar", self.entrar),
            web.get("/painel/callback", self.callback),
            web.post("/painel/sair", self.sair),
            web.get("/painel/api/eu", self.eu),
            web.post("/painel/api/ligado", self.ligado),
            web.post("/painel/api/comando", self.comando),
            web.get("/painel/api/bits", self.bits),
            web.get("/painel/api/presentes", self.presentes),
        ])
        self.app = app

    async def start(self) -> None:
        self.runner = web.AppRunner(self.app, access_log=None)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", self.port).start()
        logger.info(f"painel do site em 127.0.0.1:{self.port}")

    async def stop(self) -> None:
        if self.runner:
            await self.runner.cleanup()
            self.runner = None

    # ------------------------------------------------------------------ #
    # sessão
    # ------------------------------------------------------------------ #

    def cookie(self, response: web.Response, name: str, value: str, max_age: int) -> None:
        response.set_cookie(name, value, max_age=max_age, path="/painel", secure=True, httponly=True, samesite="Lax")

    def session(self, request: web.Request) -> dict | None:
        return unsign(request.cookies.get(SESSION_COOKIE, ""), self.secret)

    def same_origin(self, request: web.Request) -> bool:
        """Os POSTs só valem vindos do próprio site (o cookie já é SameSite=Lax; isto fecha o resto)."""
        return request.headers.get("Origin", "") == self.site

    def settings_component(self):
        """Os comandos de administração (%enable, %disable, %start, %stop) não podem ser desativados."""
        enable = self.bot.get_command("enable")
        return enable.component if enable else None

    def channel_of(self, data: dict):
        return next((c for c in self.bot.channels.values() if str(c.id) == str(data["id"])), None)

    # ------------------------------------------------------------------ #
    # login com a Twitch
    # ------------------------------------------------------------------ #

    async def entrar(self, request: web.Request) -> web.Response:
        state = secrets.token_urlsafe(24)
        url = "https://id.twitch.tv/oauth2/authorize?" + urlencode({
            "client_id": config.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(PAINEL_SCOPES),
            "state": state,
        })
        response = web.HTTPFound(url)
        self.cookie(response, STATE_COOKIE, state, 600)
        return response

    async def callback(self, request: web.Request) -> web.Response:
        state = request.query.get("state", "")
        if not state or not hmac.compare_digest(state, request.cookies.get(STATE_COOKIE, "")):
            raise web.HTTPFound(f"{self.site}/painel?erro=sessao")
        if "error" in request.query or "code" not in request.query:
            raise web.HTTPFound(f"{self.site}/painel?erro=negado")
        async with ClientSession() as session:
            async with session.post("https://id.twitch.tv/oauth2/token", data={
                "client_id": config.client_id,
                "client_secret": config.secret,
                "code": request.query["code"],
                "grant_type": "authorization_code",
                "redirect_uri": self.redirect_uri,
            }) as resp:
                if resp.status != 200:
                    logger.error(f"painel: a Twitch recusou o código ({resp.status})")
                    raise web.HTTPFound(f"{self.site}/painel?erro=twitch")
                tokens = await resp.json()
        # a TwitchIO passa a cuidar do token (renova sozinha); gravar já evita perder se o bot cair
        validated = await self.bot.add_token(tokens["access_token"], tokens["refresh_token"])
        await self.bot.save_tokens()
        user_id, login = str(validated.user_id), validated.login
        logger.info(f"painel: {login} entrou")
        response = web.HTTPFound(f"{self.site}/painel")
        self.cookie(response, SESSION_COOKIE, sign({"id": user_id, "login": login, "exp": int(time.time()) + SESSION_SECONDS}, self.secret), SESSION_SECONDS)
        response.del_cookie(STATE_COOKIE, path="/painel")
        return response

    async def sair(self, request: web.Request) -> web.Response:
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        try:
            body = await request.json()
        except Exception:
            body = {}
        if data and body.get("desconectar"):
            # apaga o token do streamer e o revoga na Twitch: o %topbits e o %topsubgifts param de funcionar no canal
            removed = await self.bot.remove_token(data["id"])
            await self.bot.save_tokens()
            if removed:
                async with ClientSession() as session:
                    await session.post("https://id.twitch.tv/oauth2/revoke", data={"client_id": config.client_id, "token": removed["token"]})
            logger.info(f"painel: {data['login']} desconectou a conta")
        response = web.json_response({"ok": True})
        response.del_cookie(SESSION_COOKIE, path="/painel")
        return response

    # ------------------------------------------------------------------ #
    # API do painel
    # ------------------------------------------------------------------ #

    async def eu(self, request: web.Request) -> web.Response:
        data = self.session(request)
        if not data:
            return web.json_response({"logado": False})
        channel = self.channel_of(data)
        result = {"logado": True, "login": data["login"], "id": data["id"], "autorizado": str(data["id"]) in self.bot.tokens,
                  "periodos": BITS_PERIOD_NAMES, "canal": None}
        if channel:
            settings = self.settings_component()
            comandos = sorted(
                ({"nome": c.name, "categoria": (c.component.__doc__ or "").strip().split("\n")[0], "ajuda": getattr(c, "description", "") or "",
                  "fixo": c.component is settings}
                 for c in set(self.bot.commands.values())
                 if not (c.component.__doc__ or "").strip().startswith("_")),
                key=lambda c: (c["categoria"], c["nome"]),
            )
            result["canal"] = {"nome": channel.name, "ligado": channel.online, "desativados": list(channel.commands_disabled), "comandos": comandos}
        return web.json_response(result)

    async def ligado(self, request: web.Request) -> web.Response:
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        channel = data and self.channel_of(data)
        if not channel:
            raise web.HTTPUnauthorized()
        body = await request.json()
        channel.start() if body.get("ligado") else channel.stop()
        return web.json_response({"ligado": channel.online})

    async def comando(self, request: web.Request) -> web.Response:
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        channel = data and self.channel_of(data)
        if not channel:
            raise web.HTTPUnauthorized()
        body = await request.json()
        command = self.bot.get_command(str(body.get("comando", "")))
        if not command:
            raise web.HTTPNotFound()
        if command.component is self.settings_component():
            raise web.HTTPBadRequest(text="esse comando não pode ser desativado")
        channel.enable_command(command.name) if body.get("ativo") else channel.disable_command(command.name)
        return web.json_response({"desativados": list(channel.commands_disabled)})

    async def bits(self, request: web.Request) -> web.Response:
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        period = request.query.get("periodo", "all")
        if period not in BITS_PERIOD_NAMES:
            raise web.HTTPBadRequest()
        try:
            leaders = await top_bits(self.bot, data["id"], period)
        except NotAuthorized:
            return web.json_response({"autorizado": False})
        except Exception as error:
            logger.error(f"painel bits de {data['login']}: {error}")
            raise web.HTTPBadGateway()
        return web.json_response({"autorizado": True, "lista": leaders})

    async def presentes(self, request: web.Request) -> web.Response:
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        try:
            gifters, total = await top_gifters(self.bot, data["id"])
        except NotAuthorized:
            return web.json_response({"autorizado": False})
        except Exception as error:
            logger.error(f"painel presentes de {data['login']}: {error}")
            raise web.HTTPBadGateway()
        return web.json_response({"autorizado": True, "lista": gifters, "total": total})
