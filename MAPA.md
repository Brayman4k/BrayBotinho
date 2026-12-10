# Mapa do código: Bobotinho (branch `2`)

Último commit: 28/10/2022. São cerca de 2.700 linhas de Python e 7.000 linhas de dados (textos e JSON).

## Arquitetura

```
python -m bobotinho
  └─ __main__.py      cria o bot, carrega todos os cogs/*.py e inicia o loop
     └─ bot.py        classe Bobotinho(twitchio.Bot): eventos, checks, erros, rotina de reconexão
        ├─ ext/       config (env vars), wrappers do TwitchIO, cache em memória, banco SQLite (`ext/database.py`), logger
        ├─ models/    ChannelModel, UserModel e ScheduledReminder, sobre SQLite
        ├─ services/  clientes HTTP de APIs externas
        ├─ cogs/      os comandos, agrupados por tema
        ├─ utils/     conversões, sorteio, tempo
        └─ data/      conteúdo estático: frases dos cookies, piadas, palavras, pets, dungeons
```

### Fluxo de uma mensagem

1. `event_message` ignora a mensagem se ela vier do próprio bot ou se o canal estiver pausado (`%stop` / `%start`).
2. `invoke`: antes do comando, `global_before_invoke` cria ou busca o usuário no banco.
3. Depois do comando rodam os `listeners`, por exemplo o aviso de volta do AFK e as respostas dos jogos.
4. Por fim, o usuário é atualizado no banco: último recado, canal e cor.

### Persistência

| Onde | O que guarda |
|---|---|
| SQLite, `channels` + `channel_disabled_commands` | canais conectados, pausa e comandos desativados |
| SQLite, `users` + `cookies`, `dungeons`, `pets`, `weddings`, `afk_status`, `reminders`, `user_settings`, `user_colors` | tudo do usuário: cookies, dungeon (classe/level/xp), pets, casamentos, AFK, lembretes, configurações |
| SQLite, `scheduled_reminders` | lembretes com data marcada (antes no Redis) |
| **Memória** (`ext/cache.py`) | estado temporário dos jogos e cooldowns |

Até a troca para SQLite, todos os dados do usuário ficavam num único item do DynamoDB, com listas aninhadas (backup em `legado/dynamodb-redis/`). Hoje cada parte tem sua tabela, mas `UserModel` mantém a mesma interface e `save()` grava tudo numa transação.

## Comandos por cog

| Cog | Comandos | Depende de |
|---|---|---|
| `cookie` | cookie, cookies (cc), gift, sm (aposta), stock, top* | banco |
| `dungeon` | ed, fed, level, rank* | banco + `data/dungeons.json`, `classes.json` |
| `games` | forca (hm), maior palavra (lw), mais palavras (mw); "complete a letra" está comentado | Dicio (raspagem do site), Genius/Spotify (só no jogo comentado) |
| `interact` | fight, hug, kiss, love/ship, pat, penis, slap, tuck | — |
| `marry` | marry, divorce, marriages (ma) | banco |
| `misc` | botinfo, bug, help, join, invite, ping, site, suggest, uptime | Discord webhook (bug, suggest, join) |
| `pets` | pet, petbuy, petname, petpat, petsell, petlist | banco + `data/pets.json` |
| `profile` | block, unblock; setbadge*, setcity*, setcolor* | banco |
| `rand` | %, choice, coinflip, joke, jokenpo, 8ball, rcg, rng, sadcat, roll | `data/*.txt`, imgur |
| `settings` | enable, disable, start, stop | banco |
| `stalker` | accountage, avatar, color, followage, firstfollow*, isafk, lastseen, live | API Helix da Twitch |
| `tools` | afk (+ variações), currency/dolar/euro/bitcoin…, math, remind, translate, weather; rafk* | CoinAPI, math.js, Google Translate (deep-translator), OpenWeather, Wit.ai, banco |

\* comandos que só levantam `NotImplementedError` (a resposta é "temporariamente desativado").

## Serviços externos

| Serviço | Arquivo | Situação provável hoje |
|---|---|---|
| Twitch (IRC + Helix) | via TwitchIO 2.4 | **precisa migrar**, ver abaixo |
| OpenWeather (`/data/2.5/weather`) | services/weather.py | o endpoint 2.5 ainda funciona no plano gratuito; conferir |
| CoinAPI | services/currency.py | o plano gratuito ficou limitado; dá para trocar por uma API gratuita (ex.: AwesomeAPI, que é brasileira) |
| math.js | services/math.py | gratuito, sem chave |
| The Color API | services/color.py | gratuito, sem chave |
| Google Translate não oficial (deep-translator) | services/translator.py | funciona, mas pode quebrar sem aviso |
| Wit.ai | services/wit_ai.py | interpreta "daqui a 2h" nos lembretes; dá para trocar por uma lib local (dateparser) |
| Dicio (raspagem de HTML) | services/dicio.py | frágil: depende do layout do site |
| Genius + Spotify | services/genius.py, spotify.py | só usados pelo jogo comentado |
| Dashbot | services/dashbot.py | nem é chamado (só TODO); pode remover |
| Bugsnag | services/bugsnag.py | opcional; dá para trocar por Sentry ou só logs |
| Discord webhook | services/discord.py | recebe bugs, sugestões e avisos de join |

## O que está desatualizado ou quebrado

### Crítico (impede o bot de funcionar bem)

1. **TwitchIO 2.4 → 3.x.** A versão 3 foi reescrita e tem outra API: EventSub em vez de IRC para ler o chat, e `send_message` pela API. Quase todo `bot.py`, `ext/commands.py` e o envio de `JOIN` cru (`_connection.send("JOIN #...")`) precisam ser adaptados.
2. **Autenticação.** O README manda usar o twitchtokengenerator.com. O certo é registrar um app em dev.twitch.tv e fazer OAuth com os scopes `user:read:chat`, `user:write:chat` e `user:bot`, com renovação automática do token.
3. **Follows.** A Twitch removeu o endpoint antigo de follows em 2023. Isso quebra:
   - `followage` (`user.fetch_follow`). O endpoint novo, *Get Channel Followers*, exige que o bot seja moderador ou que o streamer autorize.
   - `join`, que usa `fetch_followers()` para exigir 50 seguidores. Dá para trocar pelo campo `total` do endpoint novo, que é público.
4. **Python 3.9** não recebe mais suporte (out/2025). Atualizar para 3.12 ou 3.13, inclusive no Dockerfile e no Makefile.

### Importante

5. **DynamoDB.** *(Resolvido: trocado por SQLite.)* O bot faz `scan` da tabela inteira na importação (`bot.py:24`) e guarda todos os dados do usuário num item só. Para um projeto pequeno, SQLite ou Postgres com um ORM (SQLAlchemy ou Tortoise) é mais simples e barato, e tira a dependência da AWS.
6. **Dados antigos.** Não temos acesso ao banco original: os cookies, levels, pets e casamentos começam do zero.
7. **Referências ao nome e aos links.** Aparecem em `__init__.py`, `misc.py` (webhook "Adicionou o bobotinho"), README, `.env.template` e nas URLs do site. Tudo isso precisa mudar quando você escolher o nome novo.

### Bugs pequenos encontrados

- `bot.py:84`: `ctx.message.content.replace(...)` não faz nada, porque o resultado é descartado.
- `profile.py:32`: o texto de uso de `setcolor` foi copiado do `setcity`.
- `bot.py:98–103`: o tratamento de `InvalidArgument` está duplicado entre `event_message` e `event_command_error`.

## Caminho sugerido

1. Fazer fork no GitHub, mantendo a licença AGPL-3.0 e o crédito ao autor original.
2. Migrar para Python 3.12+ e TwitchIO 3, com OAuth próprio.
3. ~~Trocar DynamoDB e Redis por SQLite ou Postgres (os lembretes podem ir para o próprio banco).~~ Feito: SQLite.
4. Remover Dashbot, Genius e Spotify. Trocar Wit.ai e CoinAPI por alternativas gratuitas.
5. Corrigir followage e join.
6. Renomear o bot e atualizar textos e links.
7. Atualizar os testes (`tests/`) e só então rodar.
