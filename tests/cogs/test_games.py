# -*- coding: utf-8 -*-
import pytest

from braybotinho.services.dicio import Dicio, Word

DICIO_PAGE = '<h1 class="title">casa</h1><p class="significado textonovo"><span class="cl">substantivo feminino</span>' \
             '<span>Construção para morar.</span><span class="etim">Etimologia (origem da palavra casa). Do latim casa.</span></p>' \
             '<p class="adicional sinonimos">Sinônimos de casa: <a href="/lar/">lar</a>, <a href="/morada/">morada</a></p>'


def test_word_parser():
    word = Word(DICIO_PAGE)
    assert str(word) == "casa" and bool(word)
    assert word.word_class() == "substantivo feminino"
    assert word.etymology().startswith("Etimologia")
    assert word.meaning() == "Construção para morar."
    assert word.synonyms() == "lar, morada"
    assert not Word("<h1>Não encontrada</h1>")


async def test_dicio_exists(http):
    http.add("www.dicio.com.br/casa/", DICIO_PAGE)
    http.add("www.dicio.com.br/xablau/", "<h1>Não encontrada</h1>", status=404)
    dicio = Dicio()
    try:
        assert await dicio.exists(query="casa") is True
        assert await dicio.exists(query="xablau") is False
        assert await dicio.exists(query="abc123") is False  # nem chega a consultar
        calls = len(http.calls)
        assert await dicio.exists(query="casa") is True  # do cache
        assert len(http.calls) == calls
    finally:
        await dicio.close()


async def test_dicio_error_page_does_not_count_as_a_word(http):
    """Uma página sem o título da palavra (erro, layout novo) não pode valer como palavra: usa a reserva."""
    http.add("www.dicio.com.br/", "<html>manutenção</html>")
    http.add("api.dicionario-aberto.net/word/asdfgh", [])
    http.add("api.dicionario-aberto.net/word/saudade", [{"xml": "<entry><form><orth>Saudade</orth></form><sense><def>Lembrança.</def></sense></entry>"}])
    dicio = Dicio()
    try:
        assert await dicio.exists(query="asdfgh") is False
        assert await dicio.exists(query="saudade") is True
    finally:
        await dicio.close()


async def test_dicio_both_down_raises(http):
    http.add("www.dicio.com.br/", "erro", status=503)
    http.add("api.dicionario-aberto.net/", "erro", status=503)
    dicio = Dicio()
    try:
        with pytest.raises(LookupError):
            await dicio.exists(query="casa")
    finally:
        await dicio.close()


async def test_valid_words_in_parallel(bot, http):
    http.add("www.dicio.com.br/", "<h1>Não encontrada</h1>", status=404)
    for word in ("casa", "casaco", "casal"):
        http.add(f"www.dicio.com.br/{word}/", f"<h1>{word}</h1>")
    games = bot.get_command("mostword").component
    words = {"casa": "u1", "casaco": "u2", "xcasax": "u1", "casal": "u1"}
    assert await games.valid_words(words) == {"casa": "u1", "casaco": "u2", "casal": "u1"}


async def test_games_guard_warns_and_lets_admin_in(bot):
    """Jogos: streamer, mods e o dono do bot começam; os outros recebem um aviso (no máximo um a cada 30s)."""
    from tests.conftest import Ctx
    from braybotinho.ext.config import config

    cog = bot.get_command("quempokemon").component
    guard = type(cog).cog_guard

    def ctx(name, *, mod=False, broadcaster=False):
        c = Ctx(bot, author=name, author_id=f"id-{name}", channel="outro")
        c.author.is_mod, c.author.is_broadcaster = mod, broadcaster
        return c

    assert await guard(cog, ctx("mod", mod=True)) is True
    assert await guard(cog, ctx("dono", broadcaster=True)) is True
    admin = ctx(config.dev)
    assert await guard(cog, admin) is True and admin.replies == []

    first = ctx("espectador")
    assert await guard(cog, first) is False
    assert first.replies == ["só o streamer ou os moderadores podem começar jogos nesse canal"]
    again = ctx("espectador")
    assert await guard(cog, again) is False and again.replies == []  # sem spam do aviso
