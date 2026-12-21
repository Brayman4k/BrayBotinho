# -*- coding: utf-8 -*-
"""Cliente da API pública da Kick (docs.kick.com, OAuth 2.1 em id.kick.com).

Dois tokens:
- **token do app** (client credentials): assina os eventos de chat de qualquer canal pelo ID do canal;
- **token da conta do bot** (authorization code com PKCE): envia as mensagens no chat. Fica num arquivo fora do git
  (`KICK_TOKENS_PATH`, por padrão dentro de `db/`) e é renovado sozinho com o refresh token.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import secrets
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from aiohttp import ClientSession, ClientTimeout

__all__ = ("KickAPI", "KickError", "pkce_pair")

ID_HOST = "https://id.kick.com"
API_HOST = "https://api.kick.com/public/v1"
BOT_SCOPES = "user:read chat:write"
REFRESH_MARGIN = 300  # renova o token 5 minutos antes de vencer


class KickError(RuntimeError):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"Kick respondeu {status}: {message}")
        self.status = status


def pkce_pair() -> tuple[str, str]:
    """(code_verifier, code_challenge) para o login com PKCE (S256)."""
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


class KickAPI:
    def __init__(self, client_id: str, client_secret: str, *, tokens_path: str, redirect_uri: str) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.tokens_path = Path(tokens_path)
        self.redirect_uri = redirect_uri
        self.session: ClientSession | None = None
        self._app_token: tuple[str, float] | None = None  # (token, vence em)
        self._bot: dict[str, Any] = {}  # access_token, refresh_token, expires_at, user_id, name
        self._lock = asyncio.Lock()
        self._public_key: str | None = None
        self.load()

    # ------------------------------------------------------------------ #
    # infraestrutura
    # ------------------------------------------------------------------ #

    def _session(self) -> ClientSession:
        if self.session is None:
            self.session = ClientSession(timeout=ClientTimeout(total=15))
        return self.session

    async def close(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    def load(self) -> None:
        try:
            self._bot = json.loads(self.tokens_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            self._bot = {}

    def save(self) -> None:
        self.tokens_path.parent.mkdir(parents=True, exist_ok=True)
        self.tokens_path.write_text(json.dumps(self._bot), encoding="utf-8")
        try:
            self.tokens_path.chmod(0o600)
        except OSError:
            pass

    @property
    def bot_user(self) -> dict[str, Any]:
        """{"user_id": ..., "name": ...} da conta do bot, se ela já autorizou."""
        return {"user_id": self._bot.get("user_id"), "name": self._bot.get("name")} if self._bot else {}

    async def _token_request(self, data: dict[str, str]) -> dict[str, Any]:
        data = {"client_id": self.client_id, "client_secret": self.client_secret, **data}
        async with self._session().post(f"{ID_HOST}/oauth/token", data=data) as response:
            body = await response.json(content_type=None)
            if response.status != 200:
                raise KickError(response.status, str((body or {}).get("error") or body))
        return body

    async def _request(self, method: str, path: str, token: str, **kwargs) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        async with self._session().request(method, f"{API_HOST}{path}", headers=headers, **kwargs) as response:
            body = await response.json(content_type=None) if response.status != 204 else {}
            if response.status >= 400:
                raise KickError(response.status, str((body or {}).get("message") or body))
        return body or {}

    # ------------------------------------------------------------------ #
    # tokens
    # ------------------------------------------------------------------ #

    async def app_token(self) -> str:
        if self._app_token and self._app_token[1] - REFRESH_MARGIN > time.time():
            return self._app_token[0]
        body = await self._token_request({"grant_type": "client_credentials"})
        self._app_token = (body["access_token"], time.time() + int(body.get("expires_in") or 3600))
        return self._app_token[0]

    def authorize_url(self, state: str, challenge: str) -> str:
        query = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": BOT_SCOPES,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
        }
        return f"{ID_HOST}/oauth/authorize?{urlencode(query)}"

    async def exchange_code(self, code: str, verifier: str) -> dict[str, Any]:
        """Troca o código do login pelos tokens e diz de quem são: {"access_token", ..., "user_id", "name"}."""
        body = await self._token_request({
            "grant_type": "authorization_code", "code": code, "redirect_uri": self.redirect_uri, "code_verifier": verifier,
        })
        tokens = self._tokens_from(body)
        user = await self.current_user(tokens["access_token"])
        tokens.update(user_id=str(user.get("user_id") or ""), name=str(user.get("name") or ""))
        return tokens

    def store_bot_tokens(self, tokens: dict[str, Any]) -> None:
        self._bot = tokens
        self.save()

    @staticmethod
    def _tokens_from(body: dict[str, Any]) -> dict[str, Any]:
        return {
            "access_token": body["access_token"],
            "refresh_token": body.get("refresh_token") or "",
            "expires_at": time.time() + int(body.get("expires_in") or 3600),
        }

    async def bot_token(self) -> str:
        """Token da conta do bot, renovado se estiver perto de vencer. Erro se ela ainda não autorizou."""
        async with self._lock:
            if not self._bot.get("access_token"):
                raise KickError(401, "a conta do bot ainda não autorizou o app (abra /kick/entrar)")
            if self._bot.get("expires_at", 0) - REFRESH_MARGIN <= time.time():
                body = await self._token_request({"grant_type": "refresh_token", "refresh_token": self._bot["refresh_token"]})
                self._bot.update(self._tokens_from(body))
                self.save()
            return self._bot["access_token"]

    # ------------------------------------------------------------------ #
    # API
    # ------------------------------------------------------------------ #

    async def current_user(self, token: str) -> dict[str, Any]:
        data = (await self._request("GET", "/users", token)).get("data") or []
        return data[0] if data else {}

    async def channel(self, slug: str) -> dict[str, Any] | None:
        data = (await self._request("GET", "/channels", await self.app_token(), params={"slug": slug})).get("data") or []
        return data[0] if data else None

    async def subscriptions(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "/events/subscriptions", await self.app_token())).get("data") or []

    async def subscribe_chat(self, broadcaster_user_id: int) -> dict[str, Any]:
        payload = {
            "broadcaster_user_id": int(broadcaster_user_id),
            "events": [{"name": "chat.message.sent", "version": 1}],
            "method": "webhook",
        }
        data = (await self._request("POST", "/events/subscriptions", await self.app_token(), json=payload)).get("data") or []
        return data[0] if data else {}

    async def send_message(self, broadcaster_user_id: int, content: str, *, reply_to: str | None = None) -> dict[str, Any]:
        # "user" com o ID do canal: com "bot", a Kick ignora o canal e manda sempre no canal da própria conta do token
        payload: dict[str, Any] = {"broadcaster_user_id": int(broadcaster_user_id), "content": content[:500], "type": "user"}
        if reply_to:
            payload["reply_to_message_id"] = reply_to
        return await self._request("POST", "/chat", await self.bot_token(), json=payload)

    async def public_key(self, *, refresh: bool = False) -> str:
        """Chave pública que assina os webhooks (buscada no endpoint, nunca fixa no código: a Kick pode trocar)."""
        if self._public_key and not refresh:
            return self._public_key
        async with self._session().get(f"{API_HOST}/public-key") as response:
            body = await response.json(content_type=None)
            if response.status != 200:
                raise KickError(response.status, "não deu para buscar a chave pública")
        self._public_key = body["data"]["public_key"]
        return self._public_key
