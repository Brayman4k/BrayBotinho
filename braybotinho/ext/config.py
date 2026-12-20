# -*- coding: utf-8 -*-
import os

__all__ = ("config",)


class Config:
    stage = (os.environ.get("STAGE") or "dev")
    version = (os.environ.get("VERSION") or "0.54.0")

    # App registrado em https://dev.twitch.tv/console/apps
    client_id = os.environ["BOT_CLIENT_ID"]
    secret = os.environ["BOT_SECRET"]
    # ID numérico da conta do bot e da conta do dono (dev). Veja o README para descobrir.
    bot_id = os.environ["BOT_ID"]
    dev_id = (os.environ.get("DEV_ID") or "")
    prefix = (os.environ.get("BOT_PREFIX") or "%")
    # Intervalo mínimo entre mensagens do bot no mesmo canal (segundos)
    send_interval = float(os.environ.get("BOT_SEND_INTERVAL") or "1.1")
    dev = os.environ["DEV_NICK"].lower()

    # Servidor local que recebe o retorno do OAuth da Twitch (TwitchIO 3)
    oauth_host = (os.environ.get("OAUTH_HOST") or "localhost")
    oauth_port = int((os.environ.get("OAUTH_PORT") or "4343"))
    oauth_domain = (os.environ.get("OAUTH_DOMAIN") or "")  # ex.: bot.meusite.com (produção, com HTTPS)

    cogs_path = (os.environ.get("COGS_PATH") or "braybotinho/cogs")
    cogs = [
        module[:-3]
        for module in os.listdir(cogs_path)
        if not module.startswith("_") and module.endswith(".py")
    ]

    # Banco SQLite: um arquivo local. Use ":memory:" para testes.
    database_path = (os.environ.get("DATABASE_PATH") or "db/braybotinho.db")
    # fuso usado para ler as datas do %remind ("amanhã às 10h")
    timezone = (os.environ.get("BOT_TIMEZONE") or "America/Sao_Paulo")

    webhook_url = (os.environ.get("DISCORD_WEBHOOK_URL") or "")
    site_url = (os.environ.get("SITE_URL") or "")
    # painel do streamer no site (login com a Twitch): só liga com PAINEL_SECRET e SITE_URL no .env
    painel_secret = (os.environ.get("PAINEL_SECRET") or "")
    painel_port = int((os.environ.get("PAINEL_PORT") or "4380"))
    # Sem site, os links ficam vazios e os comandos respondem sem eles
    doc_url = (os.environ.get("DOC_URL") or (f"{site_url.rstrip('/')}/comandos" if site_url else ""))
    invite_url = (os.environ.get("INVITE_URL") or (site_url if site_url else ""))

    # %promo (só no canal do dono): endereço do bot de promoções e convite do canal de ofertas
    promo_url = (os.environ.get("PROMO_URL") or "").strip()
    promo_channel_url = (os.environ.get("PROMO_CHANNEL_URL") or "").strip()

    # Kick (em teste): app criado em kick.com/settings/developer; só liga com KICK_CLIENT_ID, KICK_CLIENT_SECRET e SITE_URL.
    # KICK_BOT é o nome da conta do bot na Kick (só ela pode autorizar em /kick/entrar) e KICK_CHANNELS os canais
    # em que o bot entra, separados por vírgula.
    kick_client_id = (os.environ.get("KICK_CLIENT_ID") or "").strip()
    kick_client_secret = (os.environ.get("KICK_CLIENT_SECRET") or "").strip()
    kick_bot = (os.environ.get("KICK_BOT") or "").strip().lower()
    kick_channels = [c.strip().lower() for c in (os.environ.get("KICK_CHANNELS") or "").split(",") if c.strip()]
    kick_tokens_path = (os.environ.get("KICK_TOKENS_PATH") or "db/kick_tokens.json")

    bugsnag_key = (os.environ.get("BUGSNAG_KEY") or "")
    currency_key = (os.environ.get("CURRENCY_KEY") or "")
    dashbot_key = (os.environ.get("DASHBOT_KEY") or "")
    genius_key = (os.environ.get("GENIUS_KEY") or "")
    spotify_client = (os.environ.get("SPOTIFY_CLIENT_ID") or "")
    spotify_secret = (os.environ.get("SPOTIFY_CLIENT_SECRET") or "")
    weather_key = (os.environ.get("WEATHER_KEY") or "")
    tmdb_key = (os.environ.get("TMDB_KEY") or "")
    football_data_key = (os.environ.get("FOOTBALL_DATA_KEY") or "")
    # %pergunta: IA gratuita da Groq (principal) e do Google Gemini (reserva)
    groq_key = (os.environ.get("GROQ_KEY") or "")
    groq_model = (os.environ.get("GROQ_MODEL") or "")
    gemini_key = (os.environ.get("GEMINI_KEY") or "")
    gemini_model = (os.environ.get("GEMINI_MODEL") or "")
    # %apoiar: chave Pix (de preferência a aleatória, para não expor e-mail, CPF ou telefone) e/ou link de doação
    support_pix = (os.environ.get("SUPPORT_PIX") or "").strip()
    support_url = (os.environ.get("SUPPORT_URL") or "").strip()
    # página /apoiar: Pix pelo Mercado Pago que vira cookies de presente sozinho (sem o token, a página fica desligada)
    mp_access_token = (os.environ.get("MP_ACCESS_TOKEN") or "").strip()
    # %valorant: chave grátis da API da HenrikDev (api.henrikdev.xyz); sem ela, o comando avisa que está desligado
    henrik_key = (os.environ.get("HENRIK_KEY") or "").strip()
    steam_key = (os.environ.get("STEAM_KEY") or "").strip()  # %dbd: chave grátis da Steam Web API
    # selo de Chat Bot: envia com o token do app onde a Twitch deixa (CHAT_BADGE=0 desliga)
    chat_badge = (os.environ.get("CHAT_BADGE") or "1").strip() not in ("0", "false", "nao", "não")
    # link ou e-mail de contato que a Wikimedia exige na identificação do bot (%wiki, %hoje)
    bot_contact = (os.environ.get("BOT_CONTACT") or "")
    witai_duration_key = (os.environ.get("WITAI_DURATION_KEY") or "")
    witai_datetime_key = (os.environ.get("WITAI_DATETIME_KEY") or "")


config = Config()
