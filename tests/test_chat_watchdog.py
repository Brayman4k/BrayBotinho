from types import SimpleNamespace


class FakeSocket:
    def __init__(self, connected=True, subs=1):
        self.connected, self.subscription_count, self.closed = connected, subs, False

    async def close(self):
        self.closed, self.connected = True, False


async def test_chat_comes_back_after_the_connection_dies(bot, monkeypatch):
    from braybotinho.models.channel import ChannelModel

    joins = []

    async def fake_join(channel):
        joins.append(channel.name)
        bot.joined[channel.name] = "sub"
        bot._websockets["bot"]["nova"] = FakeSocket()
        return True

    monkeypatch.setattr(bot, "join_channel", fake_join)
    saved = dict(bot.channels), dict(bot.joined), {k: dict(v) for k, v in bot._websockets.items()}
    bot.channels.clear(); bot.joined.clear(); bot._websockets.clear()
    try:
        for name in ("ana", "bia"):
            bot.channels[name] = ChannelModel(id=name, name=name)
            bot.joined[name] = "sub"
        alive = FakeSocket()
        bot._websockets["bot"]["s1"] = alive
        await bot.check_channels()
        assert joins == [] and bot._chat_dead_checks == 0  # conexão boa: nada muda

        dead = FakeSocket(connected=False)  # a conexão antiga fechou e não voltou (15/12/2026)
        bot._websockets["bot"] = {"s1": dead}
        await bot.check_channels()
        assert joins == [] and bot._chat_dead_checks == 1  # uma verificação só pode ser uma troca em andamento
        await bot.check_channels()
        assert sorted(joins) == ["ana", "bia"] and bot._chat_dead_checks == 0
        assert dead.closed and "s1" not in bot._websockets["bot"] and bot.chat_connected()
    finally:
        bot.channels.clear(); bot.channels.update(saved[0])
        bot.joined.clear(); bot.joined.update(saved[1])
        bot._websockets.clear(); bot._websockets.update(saved[2])
        bot._chat_dead_checks = 0


async def test_check_channels_survives_errors(bot, monkeypatch):
    async def broken(channel):
        raise RuntimeError("twitch fora")

    monkeypatch.setattr(bot, "chat_connected", lambda: (_ for _ in ()).throw(RuntimeError("x")))
    bot.joined["fantasma"] = "sub"
    try:
        await bot.check_channels()  # não pode levantar erro (a rotina pararia de rodar)
    finally:
        bot.joined.pop("fantasma", None)


def test_closing_the_old_socket_keeps_the_new_one_after_a_reconnect():
    """A troca de conexão da Twitch mantém o ID da sessão: fechar a antiga não pode apagar a nova (16/12/2026)."""
    from collections import defaultdict
    from twitchio.eventsub.websockets import Websocket

    client = SimpleNamespace(_websockets=defaultdict(dict))
    old, new = (Websocket.__new__(Websocket) for _ in range(2))
    for socket in (old, new):
        socket._shard_id, socket._client, socket._token_for, socket._session_id = None, client, "bot", "sessao"
    client._websockets["bot"]["sessao"] = new  # a nova já tomou o lugar da antiga
    old._cleanup()
    assert client._websockets["bot"]["sessao"] is new and old._closed
    new._cleanup()
    assert "sessao" not in client._websockets["bot"]


def test_the_same_message_is_handled_once(bot):
    bot._seen_messages.clear()
    assert not bot.already_seen("m1")
    assert bot.already_seen("m1")
    assert not bot.already_seen(None) and not bot.already_seen(None)
    for i in range(3000):
        bot.already_seen(f"x{i}")
    assert len(bot._seen_messages) == 2000 and not bot.already_seen("m1")
    bot._seen_messages.clear()


async def test_a_reconnect_in_progress_gets_more_time(bot, monkeypatch):
    """Conexão aberta e ainda sem inscrições: a TwitchIO está refazendo as inscrições (18/12/2026)."""
    from braybotinho.bot import CHAT_RECONNECTING_CHECKS
    from braybotinho.models.channel import ChannelModel

    joins = []

    async def fake_join(channel):
        joins.append(channel.name)
        bot.joined[channel.name] = "sub"
        return True

    monkeypatch.setattr(bot, "join_channel", fake_join)
    saved = dict(bot.channels), dict(bot.joined), {k: dict(v) for k, v in bot._websockets.items()}
    bot.channels.clear(); bot.joined.clear(); bot._websockets.clear()
    try:
        bot.channels["ana"] = ChannelModel(id="ana", name="ana")
        bot.joined["ana"] = "sub"
        resubscribing = FakeSocket(connected=True, subs=0)
        bot._websockets["bot"]["s2"] = resubscribing
        for _ in range(CHAT_RECONNECTING_CHECKS - 1):
            await bot.check_channels()
        assert joins == [] and not resubscribing.closed  # ainda dentro do prazo: não derruba a reconexão
        resubscribing.subscription_count = 1  # as inscrições voltaram
        await bot.check_channels()
        assert joins == [] and bot._chat_dead_checks == 0

        resubscribing.subscription_count = 0  # e se nunca voltarem, recomeça do zero depois do prazo
        for _ in range(CHAT_RECONNECTING_CHECKS):
            await bot.check_channels()
        assert joins == ["ana"] and resubscribing.closed
    finally:
        bot.channels.clear(); bot.channels.update(saved[0])
        bot.joined.clear(); bot.joined.update(saved[1])
        bot._websockets.clear(); bot._websockets.update(saved[2])
        bot._chat_dead_checks = 0
