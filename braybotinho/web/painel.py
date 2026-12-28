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
- POST /painel/api/adicionar   coloca o bot no canal de quem está logado (o mesmo do %join)
- POST /painel/api/categoria   {"categoria": str, "ativa": bool}: liga ou desliga uma categoria inteira de comandos
- POST /painel/api/jogos       {"todos": bool}: qualquer pessoa pode começar jogos, ou só o streamer e os mods
- POST /painel/api/idioma      {"idioma": "pt"|"en"}: língua das respostas do bot no canal
- POST /painel/api/minecraft   {"servidor": str, "bedrock": bool}: o mesmo do %setmc (servidor vazio apaga)
- POST /painel/api/limite      {"comando": str, "espera": int, "maximo": int}: tempo de espera e usos por dia
- POST /painel/api/personalizado  {"nome", "resposta", "espera", "so_mods", "novo": bool}: cria ou muda um comando personalizado
- POST /painel/api/personalizado/apagar  {"nome": str}
- POST /painel/api/automatica  {"id"?, "mensagem", "intervalo", "linhas", "so_ao_vivo", "ativa"}: cria ou muda uma mensagem automática
- POST /painel/api/automatica/apagar  {"id": int}
- GET  /painel/api/estatisticas  ?dias=7|30|90[&canal=<id>|todos]: uso dos comandos e do chat (outros canais e o total: só o dono do bot)
- GET  /painel/api/sugestoes   ?todas=1: sugestões e bugs enviados no chat (só o dono do bot)
- POST /painel/api/sugestao    {"id": int, "lida": bool}: marca uma sugestão como lida (só o dono do bot)

Página /apoiar (Pix pelo Mercado Pago que vira cookies de presente; o login aqui não pede permissão nenhuma na Twitch):
- GET  /painel/entrar?para=apoio  login só para saber quem é, e volta para a página /apoiar
- GET  /painel/api/apoio          se a página está ligada, quem está logado e quantos cookies vale cada real
- POST /painel/api/apoio/pix      {"valor": "5,00"}: cria a cobrança e devolve o QR Code e o copia e cola
- GET  /painel/api/apoio/pix/<ref>  situação da cobrança (confere no Mercado Pago e dá os cookies quando pagar)
- POST /painel/api/apoio/aviso    aviso do Mercado Pago, tópico "Order" no painel da aplicação (sem login: só serve para conferir o pedido lá)

Página /perfil/<nick> (o login aqui também não pede permissão nenhuma na Twitch):
- GET  /painel/entrar?para=perfil  login só para saber quem é, e volta para o próprio perfil
- GET  /painel/api/perfil          ?nome=<nick>: o perfil da pessoa, se for aberto ou de quem está logado
- POST /painel/api/perfil          {"privado": bool}: fecha ou abre o perfil de quem está logado
- GET  /painel/api/perfil/jogos    ?nome=<nick>: time, Valorant e Dead by Daylight (à parte, porque consulta outros serviços)
- POST /painel/api/perfil/avatar   {"pele": 0, "cabelo": 2, ...}: o avatar da dungeon de quem está logado
- POST /painel/api/perfil/titulo   {"titulo": "cookie50"}: a conquista que aparece como título (vazio tira)
- POST /painel/api/perfil/contas   {"valorant": "nome#tag", "smurf": "nome#tag", "dbd": "link da Steam"}: as contas de jogos (vazio tira do perfil)
"""
import asyncio
import base64
import hashlib
import hmac
import ipaddress
import json
import secrets
import time
from datetime import timedelta
from urllib.parse import urlencode

from aiohttp import ClientSession, web

from braybotinho import config, logger
from braybotinho.bot import FIXED_CATEGORIES, MIN_FOLLOWERS
from braybotinho.cogs.canal import PAINEL_SCOPES, BITS_PERIOD_NAMES, NotAuthorized, top_bits, top_gifters
from braybotinho.cogs.extras import parse_mc_server
from braybotinho.ext.i18n import LANGUAGES
from braybotinho.ext.usage import channel_stats, usage
from braybotinho.models.custom_command import MAX_COOLDOWN as CUSTOM_MAX_COOLDOWN, MAX_PER_CHANNEL, MAX_RESPONSE, VARIABLES, custom_commands, valid_name
from braybotinho.models.timer import INTERVALS, MAX_LINES, MAX_MESSAGE as TIMER_MAX_MESSAGE, MAX_PER_CHANNEL as TIMER_MAX, timers
from braybotinho.models.suggestion import list_suggestions, mark_suggestion
from braybotinho.models import achievements, pix_payment, profile, support
from braybotinho.models.mixins import utcnow
from braybotinho.models.user import UserModel
from braybotinho.ext.database import to_db_datetime
from braybotinho.services import dbd
from braybotinho.services.henrikdev import parse_riot_id
from braybotinho.services.mercadopago import MercadoPago
from braybotinho.web.perfil_jogos import ProfileGames

SESSION_COOKIE = "painel"
STATE_COOKIE = "painel_estado"
SESSION_SECONDS = 30 * 24 * 60 * 60
MAX_COOLDOWN = 3600  # uma hora
MAX_DAILY = 10000
PIX_CHECK_EVERY = 4  # segundos entre consultas ao Mercado Pago para a mesma cobrança, quando a página pergunta
PHOTO_SECONDS = 6 * 60 * 60  # por quanto tempo a foto de cada perfil fica guardada antes de perguntar à Twitch de novo
LIVE_SECONDS = 60  # idem, para saber se a pessoa está ao vivo
PIX_CLOSED = ("cancelled",)  # situação que o serviço do Mercado Pago devolve para pedido cancelado, expirado ou devolvido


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
        self._mp: MercadoPago | None = None
        self._pix_checked: dict[str, float] = {}
        self._photos: dict[str, tuple[float, str, str]] = {}  # id -> (até quando vale, endereço da foto, conta criada em)
        self._live: dict[str, tuple[float, dict | None]] = {}
        self.games = ProfileGames(bot)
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
            web.post("/painel/api/adicionar", self.adicionar),
            web.post("/painel/api/categoria", self.categoria),
            web.post("/painel/api/jogos", self.jogos),
            web.post("/painel/api/idioma", self.idioma),
            web.post("/painel/api/minecraft", self.minecraft),
            web.post("/painel/api/limite", self.limite),
            web.post("/painel/api/personalizado", self.personalizado),
            web.post("/painel/api/personalizado/apagar", self.apagar_personalizado),
            web.post("/painel/api/automatica", self.automatica),
            web.post("/painel/api/automatica/apagar", self.apagar_automatica),
            web.get("/painel/api/estatisticas", self.estatisticas),
            web.get("/painel/api/sugestoes", self.sugestoes),
            web.post("/painel/api/sugestao", self.sugestao),
            web.get("/painel/api/apoio", self.apoio),
            web.post("/painel/api/apoio/pix", self.apoio_pix),
            web.get("/painel/api/apoio/pix/{ref}", self.apoio_situacao),
            web.post("/painel/api/apoio/aviso", self.apoio_aviso),
            web.get("/painel/api/perfil", self.perfil),
            web.post("/painel/api/perfil", self.perfil_privacidade),
            web.get("/painel/api/perfil/jogos", self.perfil_jogos),
            web.post("/painel/api/perfil/avatar", self.perfil_avatar),
            web.post("/painel/api/perfil/titulo", self.perfil_titulo),
            web.post("/painel/api/perfil/contas", self.perfil_contas),
        ])
        kick = getattr(bot, "kick", None)
        if kick is not None:  # Kick (em teste): webhooks do chat e o login da conta do bot
            app.add_routes([
                web.post("/kick/webhook", kick.webhook),
                web.get("/kick/entrar", kick.entrar),
                web.get("/kick/callback", kick.callback),
            ])
        self.app = app

    async def start(self) -> None:
        self.runner = web.AppRunner(self.app, access_log=None)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", self.port).start()
        logger.info(f"painel do site em 127.0.0.1:{self.port}")

    async def stop(self) -> None:
        if self._mp:
            await self._mp.close()
            self._mp = None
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

    def is_owner(self, data: dict | None) -> bool:
        if not data:
            return False
        return (bool(config.dev_id) and str(data["id"]) == str(config.dev_id)) or data["login"] == config.dev

    async def channel_for_change(self, request: web.Request):
        """Para os POSTs que mudam o canal: confere a origem e a sessão e devolve (canal, corpo)."""
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        channel = data and self.channel_of(data)
        if not channel:
            raise web.HTTPUnauthorized()
        try:
            body = await request.json()
        except Exception:
            raise web.HTTPBadRequest()
        if not isinstance(body, dict):
            raise web.HTTPBadRequest()
        return channel, body

    def categories(self) -> list[tuple[str, str]]:
        """(nome da classe, título em português) das categorias que aparecem no painel."""
        found = []
        for component in self.bot._components.values():
            title = (component.__doc__ or "").strip().split("\n")[0]
            if title and not title.startswith("_"):
                found.append((type(component).__name__, title))
        return sorted(found, key=lambda c: c[1])

    def channel_data(self, channel) -> dict:
        settings = self.settings_component()
        comandos = sorted(
            ({"nome": c.name, "categoria": (c.component.__doc__ or "").strip().split("\n")[0],
              "grupo": type(c.component).__name__, "ajuda": getattr(c, "description", "") or "",
              "fixo": c.component is settings}
             for c in set(self.bot.commands.values())
             if not (c.component.__doc__ or "").strip().startswith("_")),
            key=lambda c: (c["categoria"], c["nome"]),
        )
        return {
            "nome": channel.name,
            "ligado": channel.online,
            "desativados": list(channel.commands_disabled),
            "categorias": [{"id": id, "nome": nome, "ativa": id not in channel.categories_disabled, "fixa": id in FIXED_CATEGORIES}
                           for id, nome in self.categories()],
            "jogos_todos": channel.games_everyone,
            "idioma": channel.language,
            "minecraft": channel.mc_server or "",
            "limites": {cmd: {"espera": lim.get("cooldown", 0), "maximo": lim.get("daily_max", 0)} for cmd, lim in channel.limits.items()},
            "usos_hoje": usage.today_counts(channel.id),
            "personalizados": [c.as_dict() for c in custom_commands.all(channel.id)],
            "variaveis": VARIABLES,
            "max_personalizados": MAX_PER_CHANNEL,
            "max_resposta": MAX_RESPONSE,
            "automaticas": [t.as_dict() for t in timers.of(channel.id)],
            "intervalos": list(INTERVALS),
            "max_automaticas": TIMER_MAX,
            "comandos": comandos,
        }

    # ------------------------------------------------------------------ #
    # login com a Twitch
    # ------------------------------------------------------------------ #

    async def entrar(self, request: web.Request) -> web.Response:
        # ?para=apoio e ?para=perfil: logins das páginas /apoiar e /perfil, que só precisam saber quem é (sem permissões)
        purpose = request.query.get("para")
        simple = purpose in ("apoio", "perfil")
        state = secrets.token_urlsafe(24) + (f"-{purpose}" if simple else "")
        url = "https://id.twitch.tv/oauth2/authorize?" + urlencode({
            "client_id": config.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "" if simple else " ".join(PAINEL_SCOPES),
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
            page = "perfil" if state.endswith("-perfil") else "painel"
            raise web.HTTPFound(f"{self.site}/{page}?erro=negado")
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
            if state.endswith(("-apoio", "-perfil")):
                page = "/apoiar" if state.endswith("-apoio") else "/perfil"
                # login das páginas /apoiar e /perfil: o token sem permissões só serve para saber quem é, e não é guardado
                async with session.get("https://id.twitch.tv/oauth2/validate",
                                       headers={"Authorization": f"OAuth {tokens['access_token']}"}) as resp:
                    if resp.status != 200:
                        raise web.HTTPFound(f"{self.site}{page}?erro=twitch")
                    who = await resp.json()
                user_id, login, destination = str(who["user_id"]), who["login"], page
                if page == "/perfil":
                    destination = f"/perfil/{login}"
            else:
                user_id = login = None
                destination = "/painel"
        if user_id is None:
            # a TwitchIO passa a cuidar do token (renova sozinha); gravar já evita perder se o bot cair
            validated = await self.bot.add_token(tokens["access_token"], tokens["refresh_token"])
            await self.bot.save_tokens()
            user_id, login = str(validated.user_id), validated.login
        logger.info(f"painel: {login} entrou{f' ({destination})' if destination != '/painel' else ''}")
        response = web.HTTPFound(f"{self.site}{destination}")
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
                  "periodos": BITS_PERIOD_NAMES, "dono": self.is_owner(data), "minimo_seguidores": MIN_FOLLOWERS, "canal": None}
        if channel:
            result["canal"] = await asyncio.to_thread(self.channel_data, channel)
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

    async def adicionar(self, request: web.Request) -> web.Response:
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        if self.channel_of(data) and data["login"] in self.bot.joined:
            return web.json_response({"ok": True, "ja_estava": True})
        try:
            total = await self.bot.follower_total(data["id"])
        except Exception as error:
            logger.error(f"painel: não deu para ver os seguidores de {data['login']}: {error}")
            raise web.HTTPBadGateway()
        if total < MIN_FOLLOWERS:
            return web.json_response({"ok": False, "motivo": "seguidores", "minimo": MIN_FOLLOWERS, "seguidores": total})
        if not await self.bot.add_channel(data["id"], data["login"]):
            raise web.HTTPBadGateway()
        logger.info(f"painel: {data['login']} colocou o bot no canal")
        misc = self.bot.get_command("join")
        discord = getattr(misc.component, "discord", None) if misc else None
        if discord and discord.url:
            try:
                await discord.webhook(name=data["login"], content="Adicionou o BrayBotinho (pelo painel)")
            except Exception:
                pass
        return web.json_response({"ok": True})

    async def categoria(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        category = str(body.get("categoria", ""))
        if category not in dict(self.categories()):
            raise web.HTTPNotFound()
        if category in FIXED_CATEGORIES:
            raise web.HTTPBadRequest(text="essa categoria não pode ser desligada")
        await asyncio.to_thread(channel.set_category, category, bool(body.get("ativa")))
        return web.json_response({"desligadas": list(channel.categories_disabled)})

    async def jogos(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        channel.games_everyone = bool(body.get("todos"))
        await asyncio.to_thread(channel.save)
        return web.json_response({"todos": channel.games_everyone})

    async def idioma(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        code = body.get("idioma")
        if not isinstance(code, str) or code not in LANGUAGES:
            raise web.HTTPBadRequest(text="língua desconhecida")
        channel.language = code
        await asyncio.to_thread(channel.save)
        return web.json_response({"idioma": channel.language})

    async def minecraft(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        host = str(body.get("servidor", "")).strip()
        if host:
            server = parse_mc_server(host, "bedrock" if body.get("bedrock") else "")
            if not server:
                return web.json_response({"ok": False, "motivo": "endereco"}, status=400)
        else:
            server = None
        channel.mc_server = server
        await asyncio.to_thread(channel.save)
        return web.json_response({"ok": True, "minecraft": channel.mc_server or ""})

    async def limite(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        command = self.bot.get_command(str(body.get("comando", "")))
        if not command:
            raise web.HTTPNotFound()
        if command.component is self.settings_component():
            raise web.HTTPBadRequest(text="esse comando não pode ter limite")
        try:
            cooldown, daily = int(body.get("espera") or 0), int(body.get("maximo") or 0)
        except (TypeError, ValueError):
            raise web.HTTPBadRequest()
        if not (0 <= cooldown <= MAX_COOLDOWN and 0 <= daily <= MAX_DAILY):
            raise web.HTTPBadRequest()
        await asyncio.to_thread(channel.set_limit, command.name, cooldown=cooldown, daily_max=daily)
        limit = channel.limits.get(command.name, {})
        return web.json_response({"comando": command.name, "espera": limit.get("cooldown", 0), "maximo": limit.get("daily_max", 0)})

    async def personalizado(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        name = valid_name(str(body.get("nome", ""))) or str(body.get("nome", ""))
        response = str(body.get("resposta", "")).strip()
        try:
            cooldown = int(body.get("espera") if body.get("espera") not in (None, "") else 5)
        except (TypeError, ValueError):
            raise web.HTTPBadRequest()
        if not 0 <= cooldown <= CUSTOM_MAX_COOLDOWN:
            return web.json_response({"ok": False, "motivo": f"a espera vai de 0 a {CUSTOM_MAX_COOLDOWN} segundos"}, status=400)
        problem = await asyncio.to_thread(self.bot.custom_command_problem, channel.id, name, response, new=bool(body.get("novo")))
        if problem:
            return web.json_response({"ok": False, "motivo": problem}, status=400)
        command = await asyncio.to_thread(
            custom_commands.save, channel.id, name, response, cooldown=cooldown, mod_only=bool(body.get("so_mods")),
            created_by=self.session(request)["login"],
        )
        return web.json_response({"ok": True, "comando": command.as_dict()})

    async def apagar_personalizado(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        name = valid_name(str(body.get("nome", "")))
        if not name or not await asyncio.to_thread(custom_commands.delete, channel.id, name):
            raise web.HTTPNotFound()
        return web.json_response({"ok": True})

    async def automatica(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        message = str(body.get("mensagem", "")).strip()
        try:
            interval, lines = int(body.get("intervalo", 15)), int(body.get("linhas", 5))
            id = int(body["id"]) if body.get("id") not in (None, "") else None
        except (TypeError, ValueError):
            raise web.HTTPBadRequest()
        if not message:
            return web.json_response({"ok": False, "motivo": "escreva a mensagem"}, status=400)
        if len(message) > TIMER_MAX_MESSAGE:
            return web.json_response({"ok": False, "motivo": f"a mensagem pode ter até {TIMER_MAX_MESSAGE} caracteres"}, status=400)
        if interval not in INTERVALS or not 0 <= lines <= MAX_LINES:
            raise web.HTTPBadRequest()
        if id is not None and not timers.get(channel.id, id):
            raise web.HTTPNotFound()
        if id is None and len(await asyncio.to_thread(timers.of, channel.id)) >= TIMER_MAX:
            return web.json_response({"ok": False, "motivo": f"o canal já tem {TIMER_MAX} mensagens automáticas, o máximo"}, status=400)
        timer = await asyncio.to_thread(
            timers.save, channel.id, message, interval=interval, min_lines=lines,
            live_only=bool(body.get("so_ao_vivo", True)), enabled=bool(body.get("ativa", True)), id=id,
        )
        return web.json_response({"ok": True, "automatica": timer.as_dict()})

    async def apagar_automatica(self, request: web.Request) -> web.Response:
        channel, body = await self.channel_for_change(request)
        try:
            id = int(body.get("id"))
        except (TypeError, ValueError):
            raise web.HTTPBadRequest()
        if not await asyncio.to_thread(timers.delete, channel.id, id):
            raise web.HTTPNotFound()
        return web.json_response({"ok": True})

    async def estatisticas(self, request: web.Request) -> web.Response:
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        owner = self.is_owner(data)
        channel = self.channel_of(data)
        try:
            days = int(request.query.get("dias", 7))
        except ValueError:
            raise web.HTTPBadRequest()
        if days not in (7, 30, 90):
            raise web.HTTPBadRequest()
        wanted = request.query.get("canal", "")
        if wanted and not owner:
            raise web.HTTPForbidden()  # cada streamer vê só o próprio canal
        names = {str(c.id): c.name for c in self.bot.channels.values()}
        if wanted == "todos":
            target = None
        elif wanted:
            if wanted not in names:
                raise web.HTTPNotFound()
            target = wanted
        elif channel:
            target = str(channel.id)
        elif owner:
            target = None
        else:
            raise web.HTTPUnauthorized()
        await asyncio.to_thread(usage.flush)  # o que ainda está em memória entra na conta
        stats = await asyncio.to_thread(channel_stats, target, days, usage.today())
        stats["canal"] = target or "todos"
        if owner:
            stats["canais"] = sorted(([cid, name] for cid, name in names.items()), key=lambda c: c[1].lower())
            if "por_canal" in stats:
                stats["por_canal"] = sorted(
                    ([names.get(cid, f"canal {cid}"), v["usos"], v["mensagens"]] for cid, v in stats["por_canal"].items()),
                    key=lambda c: (-c[1], c[0]))
        else:
            stats.pop("por_canal", None)
        return web.json_response(stats)

    async def sugestoes(self, request: web.Request) -> web.Response:
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        if not self.is_owner(data):
            raise web.HTTPForbidden()
        lista = await asyncio.to_thread(list_suggestions, include_read=request.query.get("todas") == "1")
        return web.json_response({"lista": lista})

    async def sugestao(self, request: web.Request) -> web.Response:
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        if not self.is_owner(data):
            raise web.HTTPForbidden()
        body = await request.json()
        try:
            id = int(body.get("id"))
        except (TypeError, ValueError):
            raise web.HTTPBadRequest()
        if not await asyncio.to_thread(mark_suggestion, id, bool(body.get("lida", True))):
            raise web.HTTPNotFound()
        return web.json_response({"ok": True})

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

    # ------------------------------------------------------------------ #
    # página /apoiar: Pix pelo Mercado Pago que vira cookies de presente
    # ------------------------------------------------------------------ #

    def mercadopago(self) -> MercadoPago | None:
        if not config.mp_access_token:
            return None
        if self._mp is None:
            self._mp = MercadoPago(config.mp_access_token)
        return self._mp

    async def apoio(self, request: web.Request) -> web.Response:
        data = self.session(request)
        return web.json_response({
            "ativo": bool(config.mp_access_token),
            "logado": bool(data),
            "login": data["login"] if data else None,
            "cookies_por_real": pix_payment.COOKIES_PER_REAL,
            "minimo": pix_payment.MIN_CENTS / 100,
            "maximo": pix_payment.MAX_CENTS / 100,
        })

    async def apoio_pix(self, request: web.Request) -> web.Response:
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        mp = self.mercadopago()
        if not mp:
            raise web.HTTPServiceUnavailable(text="o apoio por Pix ainda não está ligado")
        try:
            body = await request.json()
        except Exception:
            raise web.HTTPBadRequest()
        cents = support.parse_reais(str(body.get("valor", ""))) if isinstance(body, dict) else None
        if not cents or not pix_payment.MIN_CENTS <= cents <= pix_payment.MAX_CENTS:
            minimo, maximo = support.reais(pix_payment.MIN_CENTS), support.reais(pix_payment.MAX_CENTS)
            return web.json_response({"erro": f"escolha um valor de {minimo} a {maximo}"}, status=400)
        hour_ago = to_db_datetime(utcnow() - timedelta(hours=1))
        if await asyncio.to_thread(pix_payment.recent_count, data["id"], hour_ago) >= pix_payment.MAX_OPEN_PER_HOUR:
            return web.json_response({"erro": "muitos Pix pedidos na última hora, espere um pouco"}, status=429)
        ref = await asyncio.to_thread(pix_payment.create, data["id"], data["login"], cents)
        cookies = pix_payment.cookies_for(cents)
        try:
            pix = await mp.create_pix(
                ref=ref, cents=cents, description=f"Apoio ao BrayBotinho ({cookies} cookies de presente)",
                payer_email=f"twitch-{data['id']}@braybotinho.com.br",
            )
        except Exception as error:
            logger.error(f"apoio: não deu para criar o Pix de {data['login']}: {error}")
            await asyncio.to_thread(pix_payment.forget, ref)
            raise web.HTTPBadGateway()
        await asyncio.to_thread(pix_payment.set_mp_id, ref, pix["id"])
        logger.info(f"apoio: {data['login']} pediu um Pix de {support.reais(cents)}")
        return web.json_response({"ref": ref, "valor": support.reais(cents), "cookies": cookies, "copia_e_cola": pix["qr_code"],
                                  "qr": pix["qr_code_base64"]})

    async def settle(self, ref: str, payment: dict) -> str:
        """Confere o pagamento do Mercado Pago com a cobrança guardada e dá os cookies uma vez só. Devolve a situação."""
        row = await asyncio.to_thread(pix_payment.get, ref)
        if not row:
            return "desconhecido"
        if row["credited_on"]:
            return "pago"
        if payment["status"] == "approved":
            if payment["ref"] != ref or payment["cents"] != row["cents"] or payment["id"] != row["mp_id"]:
                logger.error(f"apoio: pagamento {payment['id']} não bate com a cobrança {ref}")
                return "pendente"
            if await asyncio.to_thread(pix_payment.mark_credited, ref):
                def credit() -> None:
                    user = UserModel.get_or_create(row["user_id"], name=row["login"])
                    user.update_cookie(earnings=row["cookies"])
                    support.add(row["login"], row["cents"])
                await asyncio.to_thread(credit)
                logger.info(f"apoio: {row['login']} pagou {support.reais(row['cents'])} e ganhou {row['cookies']} cookies")
            return "pago"
        if payment["status"] in PIX_CLOSED:
            await asyncio.to_thread(pix_payment.set_status, ref, payment["status"])
            return "cancelado"
        return "pendente"

    async def apoio_situacao(self, request: web.Request) -> web.Response:
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        ref = request.match_info["ref"]
        row = await asyncio.to_thread(pix_payment.get, ref)
        if not row or row["user_id"] != str(data["id"]):
            raise web.HTTPNotFound()
        if row["credited_on"]:
            return web.json_response({"situacao": "pago", "cookies": row["cookies"]})
        if row["status"] in PIX_CLOSED:
            return web.json_response({"situacao": "cancelado"})
        mp = self.mercadopago()
        now = time.monotonic()
        if not mp or not row["mp_id"] or now - self._pix_checked.get(ref, float("-inf")) < PIX_CHECK_EVERY:
            return web.json_response({"situacao": "pendente"})
        self._pix_checked[ref] = now
        try:
            situation = await self.settle(ref, await mp.payment(row["mp_id"]))
        except Exception as error:
            logger.error(f"apoio: não deu para conferir o Pix {ref}: {error}")
            situation = "pendente"
        return web.json_response({"situacao": situation, "cookies": row["cookies"]})

    async def apoio_aviso(self, request: web.Request) -> web.Response:
        """Aviso do Mercado Pago. Qualquer um pode chamar este endereço, por isso ele só dispara uma consulta ao
        Mercado Pago com o token do bot: os cookies só saem se o próprio Mercado Pago disser que o Pix foi pago."""
        try:
            body = await request.json()
        except Exception:
            body = {}
        body = body if isinstance(body, dict) else {}
        kind = body.get("type") or request.query.get("type") or request.query.get("topic") or ""
        payment_id = str((body.get("data") or {}).get("id") or request.query.get("data.id") or request.query.get("id") or "")
        mp = self.mercadopago()
        if kind != "order" or not payment_id.isalnum() or len(payment_id) > 64 or not mp:
            return web.json_response({"ok": True})
        try:
            payment = await mp.payment(payment_id)
        except Exception as error:
            logger.error(f"apoio: aviso do pagamento {payment_id} sem consulta: {error}")
            raise web.HTTPBadGateway()  # o Mercado Pago tenta de novo depois
        if payment["ref"].startswith("apoio-"):
            await self.settle(payment["ref"], payment)
        return web.json_response({"ok": True})

    # ------------------------------------------------------------------ #
    # página /perfil
    # ------------------------------------------------------------------ #

    async def photo(self, user_id: str) -> tuple[str, str]:
        """(endereço da foto, dia em que a conta foi criada) na Twitch; vazios se não der para saber agora."""
        until, url, created = self._photos.get(user_id, (0.0, "", ""))
        if until > time.time():
            return url, created
        found = await self.bot.fetch_user(id=user_id)
        if found:
            url = str(found.profile_image or "")
            created_at = getattr(found, "created_at", None)
            created = created_at.date().isoformat() if created_at else ""
            self._photos[user_id] = (time.time() + PHOTO_SECONDS, url, created)
        return url, created

    async def live(self, user_id: str) -> dict | None:
        """{"jogo", "desde"} se a pessoa estiver ao vivo na Twitch agora."""
        until, result = self._live.get(user_id, (0.0, None))
        if until > time.time():
            return result
        result = None
        try:
            async for stream in self.bot.fetch_streams(user_ids=[user_id], type="live", first=1):
                result = {"jogo": stream.game_name or "", "desde": stream.started_at.isoformat()}
                break
        except Exception as error:  # sem essa resposta, o perfil abre do mesmo jeito
            logger.warning(f"perfil: não deu para ver se está ao vivo ({type(error).__name__})")
        if len(self._live) > 1000:
            self._live.clear()
        self._live[user_id] = (time.time() + LIVE_SECONDS, result)
        return result

    def minecraft_of(self, user_id: str) -> str:
        """O servidor do %setmc do canal da pessoa. Um endereço só de números pode ser o da casa dela: esse não aparece."""
        server = getattr(self.channel_of({"id": user_id}), "mc_server", None) or ""
        try:
            ipaddress.ip_address(server.split(" ")[0].rsplit(":", 1)[0])
            return ""
        except ValueError:
            return server

    async def perfil(self, request: web.Request) -> web.Response:
        data = self.session(request)
        result = {"logado": data["login"] if data else None, "situacao": None, "meu": False}
        name = request.query.get("nome", "").strip().lstrip("@").lower()
        headers = {"Cache-Control": "no-store"}  # quem fecha o perfil não pode continuar aparecendo por causa de cópia guardada
        if not name:
            return web.json_response(result, headers=headers)
        found = await asyncio.to_thread(profile.find, name)
        if not found or found[0] == str(config.bot_id):
            result.update(situacao="nao_existe", meu=bool(data and data["login"] == name))
            return web.json_response(result, headers=headers)
        user_id, name = found
        mine = bool(data and str(data["id"]) == user_id)
        private = await asyncio.to_thread(profile.is_private, user_id)
        result.update(meu=mine)
        if private and not mine:
            result.update(situacao="privado")
            return web.json_response(result, headers=headers)
        details = await asyncio.to_thread(profile.profile_data, user_id)
        accounts = await asyncio.to_thread(profile.accounts, user_id)
        (photo, created), live = await asyncio.gather(self.photo(user_id), self.live(user_id))
        result.update(situacao="ok", nome=name, privado=private, foto=photo, twitch_desde=created or None, ao_vivo=live,
                      minecraft=self.minecraft_of(user_id), jogos={key: bool(value) for key, value in accounts.items()}, **details)
        if mine:
            result["titulo_chave"] = await asyncio.to_thread(profile.title_of, user_id)
            # para o formulário das contas; da Steam, só se está salva
            result["conta_valorant"], result["conta_smurf"] = accounts["valorant"], accounts["smurf"]
        return web.json_response(result, headers=headers)

    async def perfil_jogos(self, request: web.Request) -> web.Response:
        data = self.session(request)
        found = await asyncio.to_thread(profile.find, request.query.get("nome", "").strip().lstrip("@").lower())
        if not found or found[0] == str(config.bot_id):
            raise web.HTTPNotFound()
        user_id = found[0]
        if not (data and str(data["id"]) == user_id) and await asyncio.to_thread(profile.is_private, user_id):
            raise web.HTTPNotFound()
        accounts = await asyncio.to_thread(profile.accounts, user_id)
        result = await self.games.load(accounts["time"], accounts["valorant"], accounts["dbd"], accounts["smurf"])
        return web.json_response(result, headers={"Cache-Control": "no-store"})

    async def own_profile_change(self, request: web.Request) -> tuple[dict, dict]:
        """Para os POSTs do perfil: confere a origem e a sessão e devolve (quem está logado, corpo)."""
        if not self.same_origin(request):
            raise web.HTTPForbidden()
        data = self.session(request)
        if not data:
            raise web.HTTPUnauthorized()
        try:
            body = await request.json()
        except Exception:
            raise web.HTTPBadRequest()
        if not isinstance(body, dict):
            raise web.HTTPBadRequest()
        return data, body

    async def perfil_avatar(self, request: web.Request) -> web.Response:
        data, body = await self.own_profile_change(request)
        if not profile.valid_avatar(body):
            raise web.HTTPBadRequest()
        await asyncio.to_thread(profile.save_choice, data["id"], "avatar", json.dumps(body))
        return web.json_response(body)

    async def perfil_titulo(self, request: web.Request) -> web.Response:
        data, body = await self.own_profile_change(request)
        title = body.get("titulo")
        if title != "" and (title not in achievements.BY_KEY if isinstance(title, str) else True):
            raise web.HTTPBadRequest()
        if title and title not in await asyncio.to_thread(achievements.unlocked, data["id"]):
            return web.json_response({"erro": "Você ainda não tem essa conquista."}, status=400)
        await asyncio.to_thread(profile.save_choice, data["id"], "title", title)
        return web.json_response({"titulo": achievements.BY_KEY[title].name if title else ""})

    async def perfil_contas(self, request: web.Request) -> web.Response:
        data, body = await self.own_profile_change(request)
        values = {key: body[key].strip() for key in ("valorant", "smurf", "dbd") if isinstance(body.get(key), str) and len(body[key]) <= 200}
        if not values or len(values) != len(body):
            raise web.HTTPBadRequest()
        changes = {}
        for key, field in (("valorant", "valorant"), ("smurf", "valorant_smurf")):
            if key not in values:
                continue
            parsed = parse_riot_id(values[key]) if values[key] else None
            if values[key] and not parsed:
                return web.json_response({"erro": "Use o Riot ID com a tag, como nome#tag."}, status=400)
            changes[field] = "#".join(parsed) if parsed else ""
        if "dbd" in values:
            try:
                changes["dbd_steam_id"] = await self.games.steam_id(values["dbd"]) if values["dbd"] else ""
            except dbd.NotFound:
                return web.json_response({"erro": "Não achei esse perfil na Steam. Cole o link, como steamcommunity.com/id/nome."}, status=400)
            except Exception:
                return web.json_response({"erro": "A Steam não respondeu agora. Tente de novo daqui a pouco."}, status=503)
        for field, value in changes.items():  # só depois de conferir tudo
            await asyncio.to_thread(profile.save_choice, data["id"], field, value)
        return web.json_response({"ok": True})

    async def perfil_privacidade(self, request: web.Request) -> web.Response:
        data, body = await self.own_profile_change(request)
        if not isinstance(body.get("privado"), bool):
            raise web.HTTPBadRequest()
        await asyncio.to_thread(profile.set_private, data["id"], body["privado"])
        return web.json_response({"privado": body["privado"]})
