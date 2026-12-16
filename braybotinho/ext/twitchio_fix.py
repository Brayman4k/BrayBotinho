"""Correção de um defeito da TwitchIO 3 na troca de conexão do chat (EventSub por websocket).

Quando a Twitch pede uma troca de conexão ("session_reconnect"), a TwitchIO abre a conexão nova, guarda
ela em ``client._websockets`` pelo ID da sessão e fecha a antiga. Só que a sessão nova tem o mesmo ID da
antiga, e ao fechar, a antiga apaga desse dicionário a entrada com o seu ID: a conexão nova, que está
funcionando. O bot então acha que está sem conexão (``chat_connected``), entra de novo em todos os canais
por uma segunda conexão, e a primeira continua viva por fora: cada mensagem chegava duas vezes e cada
comando era respondido duas vezes (16/12/2026).

A correção: a conexão que está fechando só tira do dicionário a entrada que ainda é ela mesma.
"""

from twitchio.eventsub.websockets import Websocket


def _cleanup(self: Websocket, closed: bool = True) -> None:
    self._closed = closed
    if self._shard_id is not None or not self._client:
        return
    sockets = self._client._websockets.get(self._token_for, {})
    key = self.session_id or ""
    if sockets.get(key) is self:
        sockets.pop(key, None)


def apply() -> None:
    Websocket._cleanup = _cleanup  # type: ignore[method-assign]
