# -*- coding: utf-8 -*-
import os

__all__ = ("config",)


class Config:
    stage = (os.environ.get("STAGE") or "dev")
    version = (os.environ.get("VERSION") or "0.0.0")

    # App registrado em https://dev.twitch.tv/console/apps
    client_id = os.environ["BOT_CLIENT_ID"]
    secret = os.environ["BOT_SECRET"]
    # ID numérico da conta do bot e da conta do dono (dev). Veja o README para descobrir.
    bot_id = os.environ["BOT_ID"]
    dev_id = (os.environ.get("DEV_ID") or "")
    prefix = (os.environ.get("BOT_PREFIX") or "%")
    dev = os.environ["DEV_NICK"].lower()

    # Servidor local que recebe o retorno do OAuth da Twitch (TwitchIO 3)
    oauth_host = (os.environ.get("OAUTH_HOST") or "localhost")
    oauth_port = int((os.environ.get("OAUTH_PORT") or "4343"))
    oauth_domain = (os.environ.get("OAUTH_DOMAIN") or "")  # ex.: bot.meusite.com (produção, com HTTPS)

    cogs_path = (os.environ.get("COGS_PATH") or "bobotinho/cogs")
    cogs = [
        module[:-3]
        for module in os.listdir(cogs_path)
        if not module.startswith("_") and module.endswith(".py")
    ]

    redis_url = os.environ.get("REDIS_URL")

    aws_access_key_id = os.environ.get("AWS_ACCESS_KEY_ID")
    aws_secret_access_key = os.environ.get("AWS_SECRET_ACCESS_KEY")
    aws_region_name = (os.environ.get("AWS_REGION_NAME") or "us-east-1")

    webhook_url = (os.environ.get("DISCORD_WEBHOOK_URL") or "")
    site_url = (os.environ.get("SITE_URL") or "")
    doc_url = (os.environ.get("DOC_URL") or f"{site_url}/docs/help")
    invite_url = (os.environ.get("INVITE_URL") or f"{site_url}/invite")

    bugsnag_key = (os.environ.get("BUGSNAG_KEY") or "")
    currency_key = (os.environ.get("CURRENCY_KEY") or "")
    dashbot_key = (os.environ.get("DASHBOT_KEY") or "")
    genius_key = (os.environ.get("GENIUS_KEY") or "")
    spotify_client = (os.environ.get("SPOTIFY_CLIENT_ID") or "")
    spotify_secret = (os.environ.get("SPOTIFY_CLIENT_SECRET") or "")
    weather_key = (os.environ.get("WEATHER_KEY") or "")
    witai_duration_key = (os.environ.get("WITAI_DURATION_KEY") or "")
    witai_datetime_key = (os.environ.get("WITAI_DATETIME_KEY") or "")


config = Config()
