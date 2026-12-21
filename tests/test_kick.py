# -*- coding: utf-8 -*-
import base64
import json
from types import SimpleNamespace as NS

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from braybotinho.kick.bridge import PHASE_ONE_COMMANDS, KickBridge, parse_arguments, verify_signature

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC = KEY.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def sign(message_id, timestamp, body: bytes) -> str:
    signed = f"{message_id}.{timestamp}.".encode() + body
    return base64.b64encode(KEY.sign(signed, padding.PKCS1v15(), hashes.SHA256())).decode()


def event(content, *, sender_id=500, name="Fulano", mod=False, message_id="m1"):
    badges = [{"type": "moderator", "text": "Moderator"}] if mod else []
    return {
        "message_id": message_id,
        "broadcaster": {"user_id": 9, "username": "Canal", "channel_slug": "canal"},
        "sender": {"user_id": sender_id, "username": name, "identity": {"username_color": "#FF0000", "badges": badges}},
        "content": content,
    }


@pytest.fixture
def bridge(bot, tmp_path, monkeypatch):
    from braybotinho.ext.config import config

    monkeypatch.setattr(config, "kick_client_id", "id")
    monkeypatch.setattr(config, "kick_client_secret", "segredo")
    monkeypatch.setattr(config, "site_url", "https://exemplo.com")
    monkeypatch.setattr(config, "kick_bot", "braybotinho")
    monkeypatch.setattr(config, "kick_tokens_path", str(tmp_path / "kick.json"))
    monkeypatch.setattr(config, "send_interval", 0)
    instance = KickBridge(bot)
    sent = []

    async def send_message(broadcaster_id, content, *, reply_to=None):
        sent.append((broadcaster_id, content, reply_to))

    async def public_key(*, refresh=False):
        return PUBLIC

    monkeypatch.setattr(instance.api, "send_message", send_message)
    monkeypatch.setattr(instance.api, "public_key", public_key)
    instance.sent = sent
    return instance


def test_signature():
    body = b'{"a": 1}'
    good = sign("id1", "2026-12-20T10:00:00Z", body)
    assert verify_signature(PUBLIC, "id1", "2026-12-20T10:00:00Z", body, good)
    assert not verify_signature(PUBLIC, "id1", "2026-12-20T10:00:00Z", b'{"a": 2}', good)
    assert not verify_signature(PUBLIC, "id2", "2026-12-20T10:00:00Z", body, good)
    assert not verify_signature(PUBLIC, "id1", "2026-12-20T10:00:00Z", body, "lixo")


def test_phase_one_commands_exist(bot):
    for name in PHASE_ONE_COMMANDS:
        assert bot.get_command(name) is not None, name


def test_parse_arguments(bot):
    assert parse_arguments(bot.get_command("choice"), "pizza ou sushi") == ([], {"content": "pizza ou sushi"})
    assert parse_arguments(bot.get_command("choice"), "") == (None, {})
    assert parse_arguments(bot.get_command("roll"), "") == ([], {})
    assert parse_arguments(bot.get_command("roll"), "2d6 extra") == (["2d6"], {})
    assert parse_arguments(bot.get_command("boatos"), "@Ciclano") == (["ciclano"], {})


async def test_ping_replies_on_kick(bridge):
    await bridge.handle_chat(event("%ping"))
    assert bridge.sent == [(9, "pong 🏓", "m1")]


async def test_only_released_commands_and_cooldown(bridge):
    await bridge.handle_chat(event("%cookie"))  # ainda não liberado na Kick
    await bridge.handle_chat(event("oi, tudo bem?"))
    assert bridge.sent == []
    await bridge.handle_chat(event("%PING", message_id="m2"))
    await bridge.handle_chat(event("%ping", message_id="m3"))  # tempo de espera
    assert len(bridge.sent) == 1


async def test_bot_ignores_itself(bridge):
    bridge.api.store_bot_tokens({"access_token": "x", "refresh_token": "y", "expires_at": 9e12, "user_id": "777", "name": "braybotinho"})
    await bridge.handle_chat(event("%ping", sender_id=777))
    assert bridge.sent == []


async def test_boatos_uses_kick_chatters(bridge, bot):
    await bridge.handle_chat(event("bom dia", sender_id=600, name="Ciclano", message_id="a"))
    await bridge.handle_chat(event("%boatos", sender_id=500, name="Fulano", message_id="b"))
    assert "@ciclano " in bridge.sent[0][1]
    assert "kick:9" in bot.recent_chatters and "kick:600" in bot.recent_chatters["kick:9"]


async def test_choice_with_emotes(bridge):
    await bridge.handle_chat(event("%choice [emote:1:KEKW] ou [emote:2:Pog]"))
    assert bridge.sent[0][1] in ("eu escolhi: KEKW", "eu escolhi: Pog")


class Request:
    def __init__(self, body: bytes, headers: dict, query: dict | None = None):
        self._body, self.headers, self.query = body, headers, query or {}

    async def read(self):
        return self._body


async def test_webhook_checks_signature_and_ignores_repeats(bridge):
    import asyncio

    body = json.dumps(event("%ping", message_id="w1")).encode()
    headers = {"Kick-Event-Message-Id": "e1", "Kick-Event-Message-Timestamp": "t", "Kick-Event-Type": "chat.message.sent"}
    forged = await bridge.webhook(Request(body, {**headers, "Kick-Event-Signature": base64.b64encode(b"x" * 256).decode()}))
    assert forged.status == 403
    good = {**headers, "Kick-Event-Signature": sign("e1", "t", body)}
    assert (await bridge.webhook(Request(body, good))).status == 200
    assert (await bridge.webhook(Request(body, good))).status == 200  # a Kick reenviou: não responde de novo
    await asyncio.gather(*bridge._tasks)
    assert len(bridge.sent) == 1


async def test_only_the_bot_account_can_authorize(bridge, monkeypatch):
    from aiohttp import web

    async def exchange(code, verifier):
        return {"access_token": "a", "refresh_token": "r", "expires_at": 9e12, "user_id": "1", "name": code}

    monkeypatch.setattr(bridge.api, "exchange_code", exchange)
    with pytest.raises(web.HTTPFound) as redirect:
        await bridge.entrar(Request(b"", {}))
    assert redirect.value.location.startswith("https://id.kick.com/oauth/authorize?")
    state = next(iter(bridge._logins))
    denied = await bridge.callback(Request(b"", {}, {"state": state, "code": "outra_conta"}))
    assert denied.status == 403 and not bridge.api.bot_user
    with pytest.raises(web.HTTPFound):
        await bridge.entrar(Request(b"", {}))
    state = next(iter(bridge._logins))
    ok = await bridge.callback(Request(b"", {}, {"state": state, "code": "BrayBotinho"}))
    assert ok.status == 200 and bridge.api.bot_user["name"] == "BrayBotinho"
    assert (await bridge.callback(Request(b"", {}, {"state": state, "code": "x"}))).status == 400  # state já usado


async def test_send_message_goes_to_the_channel(tmp_path, monkeypatch):
    from braybotinho.kick.api import KickAPI

    api = KickAPI("id", "segredo", tokens_path=str(tmp_path / "t.json"), redirect_uri="x")
    api.store_bot_tokens({"access_token": "tok", "refresh_token": "r", "expires_at": 9e12, "user_id": "1", "name": "bot"})
    calls = []

    async def request(method, path, token, **kwargs):
        calls.append((method, path, token, kwargs["json"]))
        return {}

    monkeypatch.setattr(api, "_request", request)
    await api.send_message(9, "oi", reply_to="abc")
    assert calls == [("POST", "/chat", "tok", {"broadcaster_user_id": 9, "content": "oi", "type": "user", "reply_to_message_id": "abc"})]
