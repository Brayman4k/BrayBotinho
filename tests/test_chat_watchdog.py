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
