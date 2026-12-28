# Mapa do código: BrayBotinho

Atualizado em 20/12/2026 (v0.53.0). São cerca de 13.500 linhas de Python em `braybotinho/`, 22 cogs, 45 clientes de APIs externas e mais de 300 testes. A lista completa de comandos fica no [COMANDOS.md](COMANDOS.md), gerado a partir do código.

## Arquitetura

O bot é **um único processo Python** (`python -m braybotinho`), rodando como serviço do systemd na VPS em `/opt/braybotinho`. O painel do streamer, as rotinas e o chat dividem o mesmo loop `asyncio`: não há processos separados nem fila externa.

```
python -m braybotinho
  └─ __main__.py      cria o bot, carrega os cogs e inicia o loop
     └─ bot.py        BrayBotinho(twitchio.commands.Bot): conexão com o chat, envio, verificações, rotinas
        ├─ ext/       config (.env), banco SQLite, contagem de uso (usage.py), cache, logger,
        │             decorators dos comandos (commands.py), correção da TwitchIO (twitchio_fix.py)
        ├─ cogs/      os comandos, agrupados por tema (cookie, dungeon, interact, extras, misc…)
        ├─ models/    acesso ao banco: usuário, canal, timers, comandos personalizados, Pix, snapshots do DBD
        ├─ services/  clientes HTTP de APIs externas (HenrikDev, Steam, dbd.tricky.lol, TMDB, Mercado Pago, IA…)
        ├─ web/       painel do streamer (aiohttp em 127.0.0.1, atrás do Caddy)
        ├─ kick/      ponte com a Kick (em teste): API, webhooks e contexto dos comandos
        ├─ utils/     conversões, sorteio, tempo
        └─ data/      textos e JSON estáticos (cookies, dungeons, perks em português, boatos…)
site/                 braybotinho.com.br, estático, servido pelo Caddy (dados gerados por scripts/site_data.py)
scripts/              backup do banco, COMANDOS.md, dados do site, preparação do servidor
tests/                pytest, com o banco em memória e a internet simulada (fixture `http`)
```

### Conexão com a Twitch

- **TwitchIO 3**, com o chat lido pelo **EventSub por websocket**. "Estar num canal" é ter a assinatura `channel.chat.message` daquele canal (`bot.joined` guarda o ID de cada assinatura).
- **Tokens:** o token de usuário da conta do bot fica em `.tio.tokens.json` (nunca vai para o git) e é renovado sozinho. Permissões: `user:read:chat`, `user:write:chat`, `user:bot`, `moderator:read:followers` e `moderator:read:chatters`. Para mudar as permissões, a conta do bot autoriza de novo em `http://localhost:4343/oauth?scopes=...`, que no servidor só responde em localhost (acesso por túnel SSH).
- **Envio:** tenta primeiro o token do app, que dá o selo de Chat Bot; se a Twitch recusar, usa o token de usuário do bot e só tenta o do app de novo naquele canal depois de 1 hora.
- **Vigia do chat** (`check_channels`, a cada 30s): entra nos canais que faltam e, se a conexão morrer, recomeça do zero (depois de 1 minuto sem conexão, ou de 3 minutos com uma conexão aberta que ainda está refazendo as assinaturas).
- **`ext/i18n.py`:** a língua das respostas, por canal (`channels.language`, `%idioma` ou painel). O texto em português no código é a chave: `tr("você rolou {total}", total=total)`; as traduções ficam em `data/en/textos.json`, e piadas, cookies e boatos têm arquivos próprios em `data/en/`. O `event_message` define a língua numa `ContextVar`, que vale para tudo o que roda por aquela mensagem. Comando que ainda não usa `tr` responde em português.
- **`ext/twitchio_fix.py`:** corrige um defeito da TwitchIO na troca de conexão pedida pela Twitch, que fazia o bot abrir uma segunda conexão e responder tudo duas vezes (v0.50.1).

### Fluxo de uma mensagem

1. `event_message` ignora as mensagens do próprio bot e as de chat compartilhado, e descarta mensagens com ID repetido.
2. Anota quem falou (para o `%tinder`, o `%boatos` e as estatísticas do painel).
3. Se o canal estiver pausado (`%stop`), para aqui.
4. Remove os caracteres invisíveis que Chatterino e 7TV colocam nas mensagens.
5. Tenta um **comando personalizado** do canal; se não houver, chama o **comando do bot**, que antes passa pelo `global_guard` (comando ou categoria desativados no painel, tempo de espera e limite diário do streamer) e pelo `before_invoke` (carrega a ficha da pessoa e conta o uso para as estatísticas e para o `%fãs`).
6. A atividade da pessoa (último recado, canal, cor) entra no lote que vai para o banco.
7. Rodam os **ouvintes** (`bot.listeners`): volta do AFK, respostas dos jogos, pirâmide.

### Rotinas em segundo plano (`@routine`)

| Rotina | Intervalo | O que faz |
|---|---|---|
| `check_channels` | 30s | vigia da conexão com o chat |
| `flush_activity_routine` | 5s | grava no banco a atividade e as contagens acumuladas em memória |
| `send_timers` | curto | mensagens automáticas dos streamers, com o canal ao vivo |
| `routine_dbd` (cog extras) | 15 min | foto das estatísticas da Steam dos perfis de DBD, para o `%dbd hoje/semana` |

## Fila de envio

Não há fila externa (Redis, RabbitMQ): a fila é feita com o próprio `asyncio`, em `BrayBotinho.send_chat`.

- **Um `asyncio.Lock` por canal:** as respostas de um canal saem uma de cada vez, na ordem em que chegaram; canais diferentes não esperam uns pelos outros.
- **Intervalo mínimo** de 1,1s entre mensagens no mesmo canal (`BOT_SEND_INTERVAL`), para não bater no limite da Twitch onde o bot não é moderador.
- **429 (limite de mensagens):** espera 2s e tenta de novo, uma vez.
- **Mensagem idêntica em menos de 30s:** a Twitch recusa; o bot acrescenta um caractere invisível no final e reenvia.
- **Gravações em lote:** a atividade do chat, as mensagens por pessoa, os usos de comandos e a contagem do `%fãs` ficam em dicionários na memória (`models/user.py` e `ext/usage.py`) e vão para o banco a cada 5s numa transação só. Se a gravação falhar, voltam para a memória e entram no lote seguinte; ao desligar, o bot grava o que sobrou.

O que está esperando na memória (mensagens no intervalo de 1,1s, lote de 5s) se perde se o processo cair de repente. Com a escala atual, isso não pesa.

## Banco de dados

**SQLite**, um arquivo em `db/braybotinho.db` (fora do git), em `ext/database.py`.

- **Configuração:** modo WAL (leitura não bloqueia escrita), `synchronous = NORMAL`, chaves estrangeiras ligadas.
- **Acesso:** uma conexão compartilhada, protegida por um `threading.RLock`. As consultas rodam fora do loop com `asyncio.to_thread`, para não travar o chat. Escritas em grupo usam `db.transaction()` (`BEGIN IMMEDIATE`).
- **Esquema:** 34 tabelas, versão 17 (`PRAGMA user_version`).

| Tabelas | O que guardam |
|---|---|
| `users`, `cookies`, `dungeons`, `pets`, `weddings`, `afk_status`, `reminders`, `scheduled_reminders`, `user_settings`, `user_colors`, `aura`, `hogwarts_houses`, `size_bonus` | tudo da pessoa: cookies, dungeon, pets, casamentos, AFK, lembretes, configurações, compras da loja |
| `channels`, `channel_disabled_commands`, `channel_disabled_categories`, `channel_command_limits`, `custom_commands`, `timers` | canais, pausa, o que o streamer configurou no painel, Riot ID, Steam ID, servidor de Minecraft |
| `ranking_participants`, `ranking_channel_participants`, `aura_channels` | quem entra em cada ranking, no geral e por canal |
| `command_usage`, `chat_messages`, `fan_uses` | estatísticas por dia: usos de comandos por canal, mensagens por pessoa, comandos por pessoa (`%fãs`) |
| `dbd_snapshots` | fotos das estatísticas da Steam no DBD, quando mudam |
| `supports`, `pix_payments` | apoios por Pix (Mercado Pago) e os cookies de recompensa |
| `petpat_visits` | a visita do dia do jogo PetPat em cada canal (`%petpat`): até quando vai e se já acabou |
| `petpat_people` | quem conversou durante a visita; apagado assim que o jogo fica sabendo |
| `profile_privacy` | quem deixou o perfil do site privado ou aberto (`models/profile.py`, `%perfil` e `/perfil`) |
| `achievements` | as conquistas ganhas de cada um, que também viram título no perfil (`models/achievements.py`) |
| `profile_history` | a aura e o XP da dungeon no fim de cada dia em que mudaram, para o gráfico do perfil (`models/profile_history.py`, gravado pela rotina de `cogs/profile.py`) |
| `profile_choices` | o avatar (desenhado em `site/avatar.js`) e as contas de jogos do perfil (`models/profile.py`, consultas em `web/perfil_jogos.py`) |
| `suggestions` | `%bug` e `%sugestao`, que o dono vê no painel |

- **Migrações:** sem ferramenta. Tabelas novas entram com `CREATE TABLE IF NOT EXISTS` toda vez que o bot liga; colunas novas entram pelo laço de `ALTER TABLE` em `_connect`, que confere `PRAGMA table_info`. Não há como desfazer uma mudança: o backup é a rede de segurança.
- **Datas:** gravadas sem fuso por `to_db_datetime`, que não converte; quem chama passa sempre UTC.
- **Backup:** `scripts/backup.py`, pela API de backup do SQLite (cópia consistente com o bot rodando), com envio opcional para a nuvem.
- **Histórico:** até 2022 o usuário inteiro ficava num item do DynamoDB e os lembretes no Redis (backup em `legado/dynamodb-redis/`). Na retomada tudo foi para o SQLite, com uma tabela por assunto.

## Servidor e publicação

- **VPS** com o bot (serviço `braybotinho`, usuário `bot`) e o **Caddy**, que serve o `site/` e encaminha as rotas do painel para o bot.
- **Segredos** só no `.env` do servidor (chaves de APIs, Mercado Pago, IA), nunca no git.
- **Publicar uma versão:** `git pull` no servidor, `scripts/site_data.py comandos` (lista de comandos do site) e `systemctl restart braybotinho`; depois conferir no log `channels=20/20`.
- O bot nunca roda no PC e no servidor ao mesmo tempo: seriam duas respostas para cada comando.

## Limites e próximos passos

- **Um processo e um arquivo** dão conta de dezenas ou centenas de canais. Para vários processos (por exemplo, a Kick num processo próprio) seria preciso trocar o SQLite por Postgres e a fila em memória por uma fila de verdade.
- **Kick (fase 1, em teste):** `braybotinho/kick/` recebe os webhooks do chat em `/kick/webhook` (rota do servidor do painel), confere a assinatura, e chama os comandos liberados (`PHASE_ONE_COMMANDS`) com um contexto que imita o da TwitchIO. As respostas saem pela API de chat da Kick, uma de cada vez por canal. Quem usa pela Kick fica no banco como `kick:<id>`. Próximas fases: liberar mais comandos, `%join` pela Kick, canais da Kick no painel.
- **Ideias guardadas:** cargos de mods no painel.
