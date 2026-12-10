# Backup: versão com DynamoDB + Redis

Cópia, **só para consulta**, de como o banco funcionava antes da troca para SQLite
(já com a migração para TwitchIO 3 aplicada). Nada aqui é importado pelo bot.

| Arquivo | O que era |
|---|---|
| `bobotinho/models/user.py` | `UserModel` (pynamodb): um item por usuário, com cookies, dungeons, pets, lembretes, casamentos, AFK e configurações aninhados (MapAttribute/ListAttribute) |
| `bobotinho/models/channel.py` | `ChannelModel` (pynamodb): canais e comandos desativados |
| `bobotinho/models/mixins.py` | `created_on`/`updated_on` (atributos `co`/`uo` no DynamoDB) |
| `bobotinho/ext/redis.py` | Cliente Redis usado pelos lembretes agendados |
| `bobotinho/cogs/tools.py` | `remind ... in/on/at` gravava no sorted set `reminders` do Redis, no formato `para:|:de:|:mensagem:|:data_alvo:|:data_criação` com score = timestamp; `routine_remind` lia esse set |
| `bobotinho/bot.py` | Carregava os canais com `ChannelModel.scan()` |
| `bobotinho/ext/config.py` | Variáveis `AWS_*`, `REDIS_URL` e `STAGE` (tabelas `user`/`channel` em prod, `user-dev`/`channel-dev` fora dela) |
| `requirements.txt`, `.env.template`, `docker-compose.yml` | Dependências e configuração da época |

O histórico completo também está no git: branch `2` do repositório original
(DynamoDB a partir do commit `c4ba6c7`, out/2022; Redis a partir de `dbdac23`).
Antes disso o bot usou PostgreSQL (Heroku e depois AWS RDS) com Tortoise ORM.
