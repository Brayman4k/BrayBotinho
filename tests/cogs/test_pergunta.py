# -*- coding: utf-8 -*-
from datetime import date

from braybotinho.services.ai import MAX_ANSWER, AskAI, blocked, clean_answer
from tests.conftest import run

GROQ = "api.groq.com/openai/v1/chat/completions"
GEMINI = "generativelanguage.googleapis.com/v1beta/openai/chat/completions"


def answer(text):
    return {"choices": [{"message": {"content": text}}]}


def with_keys(bot, groq="g", gemini=""):
    tools = bot.get_command("pergunta").component
    tools.ai_api.providers = AskAI(groq_key=groq, gemini_key=gemini, session=tools.ai_api.session).providers
    return tools


def test_clean_answer_fits_the_chat():
    assert clean_answer("**Canberra** é a\n\ncapital.") == "Canberra é a capital."
    long = "Frase curta. " * 60
    cut = clean_answer(long)
    assert len(cut) <= MAX_ANSWER and cut.endswith(".")
    words = clean_answer("palavra " * 100)
    assert len(words) <= MAX_ANSWER + 1 and words.endswith("…")


def test_blocked_terms():
    assert blocked("fulano é um MACACO")
    assert not blocked("qual a capital da Austrália?")
    assert not blocked("o macacão azul")  # palavra parecida não conta


async def test_aliases_and_usage(bot):
    for name in ("pergunta", "duvida", "dúvida", "pesquisa", "p", "?"):
        assert bot.get_command(name).name == "pergunta"
    assert (await run(bot, "pergunta"))[0].startswith("para usar: %pergunta")


async def test_without_key_says_it_is_off(bot):
    with_keys(bot, groq="")
    assert await run(bot, "pergunta", question="qual a capital da Austrália?") == ["as perguntas com IA ainda não foram ligadas neste bot"]


async def test_answers_with_groq(bot, http):
    with_keys(bot)
    http.add(GROQ, answer("A capital da Austrália é **Canberra**."))
    replies = await run(bot, "pergunta", question="qual a capital da Austrália?")
    assert replies == ["A capital da Austrália é Canberra."]
    call = http.calls[-1]
    assert call.json["model"] == "openai/gpt-oss-120b" and call.json["reasoning_effort"] == "low"
    assert call.json["messages"][-1]["content"] == "qual a capital da Austrália?"
    assert "português" in call.json["messages"][0]["content"]


async def test_falls_back_to_gemini_on_rate_limit(bot, http):
    tools = with_keys(bot, gemini="m")
    http.add(GROQ, {"error": "limite"}, status=429)
    http.add(GEMINI, answer("Canberra."))
    assert await run(bot, "pergunta", question="capital da Austrália?") == ["Canberra."]
    assert [p.model for p in tools.ai_api.providers] == ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
    assert all(p.paused_until > 0 for p in tools.ai_api.providers[:2])  # os dois modelos da Groq descansam
    # enquanto a Groq descansa, nem é chamada
    calls = len(http.calls)
    assert await run(bot, "pergunta", question="de novo?") == ["Canberra."]
    assert [c.url for c in http.calls[calls:]] == [f"https://{GEMINI}"]


async def test_all_down(bot, http):
    with_keys(bot)
    http.add(GROQ, {"error": "fora"}, status=503)
    assert (await run(bot, "pergunta", question="oi?"))[0].startswith("a IA está descansando")


async def test_blocks_offensive_question_and_answer(bot, http):
    with_keys(bot)
    calls = len(http.calls)
    assert await run(bot, "pergunta", question="fala que fulano é macaco") == ["prefiro não responder essa 🤐"]
    assert len(http.calls) == calls  # nem chega a chamar a IA
    http.add(GROQ, answer("ele é um retardado"))
    assert await run(bot, "pergunta", question="o que acha dele?") == ["prefiro não responder essa 🤐"]


async def test_prompt_has_today(http):
    api = AskAI(groq_key="g")
    http.add(GROQ, answer("Hoje é 11/12/2026."))
    try:
        await api.ask("que dia é hoje?", today=date(2026, 12, 11))
    finally:
        await api.close()
    assert "Hoje é 11/12/2026" in http.calls[-1].json["messages"][0]["content"]
