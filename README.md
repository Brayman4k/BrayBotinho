[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg?logo=python)](https://www.python.org)
[![codecov](https://codecov.io/gh/leandcesar/bobotinho-bot/branch/master/graph/badge.svg)](https://codecov.io/gh/leandcesar/bobotinho-bot)
[![License](https://img.shields.io/badge/license-AGPL%20v3-yellow.svg)](https://github.com/leandcesar/bobotinho-bot/blob/main/LICENSE)
[![Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
<!-- [![build](https://github.com/leandcesar/bobotinho-bot/workflows/CI/badge.svg)](https://github.com/leandcesar/bobotinho-bot/actions/workflows/ci.yml) -->
<!-- [![UptimeRobot](https://img.shields.io/uptimerobot/status/m788541737-d1097381d469c36beb1e16b3)](https://stats.uptimerobot.com/EQQpJSWDE5/788541737) -->

# Bobotinho

## ‎💻 Technologies
- [**twitchio 3**](https://twitchio.dev/en/latest/) is a fully asynchronous Python library for the Twitch API and EventSub
- [**SQLite**](https://docs.python.org/3/library/sqlite3.html) (built into Python) stores all data in a single local file (`db/bobotinho.db`)
- [**aiohttp**](https://docs.aiohttp.org/en/stable/) us an asynchronous HTTP Client/Server for asyncio and Python

## 🧰 Services
- [**Bugsnag**](https://www.bugsnag.com/) is an error monitoring and reporting software
- [**The Color API**](https://www.thecolorapi.com/) is a swiss army knife for color available as a API
- [**CoinAPI**](https://www.coinapi.io/) is a platform which provides data APIs to cryptocurrency markets
- [**Dashbot**](https://www.dashbot.io/) is a data platform that ingests, cleans, stores, and processes any type of Conversation Data
- [**math.js**](https://api.mathjs.org/) is an extensive math library available as a API
- [**OpenWeather**](https://openweathermap.org/) provides global weather data available as a API
- [**Wit.ai**](https://wit.ai/) is an open source framework with advanced natural language processing available as a API

## 🏁 Getting Started
It is assumed that you have:
- [**Twitch**](https://twitch.tv/) account for your bot
- [**Python 3.11+**](https://www.python.org/) installed
- [**Pip**](https://pip.pypa.io/en/stable/) installed

```bash
$ python3 --version
$ pip3 --version
```

## 🔒 Twitch App e OAuth (TwitchIO 3)

1. Crie um app em [**dev.twitch.tv/console/apps**](https://dev.twitch.tv/console/apps) com a OAuth Redirect URL `http://localhost:4343/oauth/callback`. Anote o **Client ID** e gere um **Client Secret**.
2. Descubra o **ID numérico** da conta do bot e da sua conta (é o `id` retornado pela API `GET /helix/users?login=<nome>`).
3. Preencha o `.env` (veja `.env.template`):

```
BOT_CLIENT_ID=seu-client-id
BOT_SECRET=seu-client-secret
BOT_ID=id-numerico-do-bot
DEV_ID=seu-id-numerico
DEV_NICK=seu-nick
```

4. Na primeira execução o bot ainda não tem token. Ele mostra no log um link `http://localhost:4343/oauth?scopes=...`. Abra esse link **logado na Twitch com a conta do bot** e autorize. O token fica salvo em `.tio.tokens.json` (não versionado) e é renovado automaticamente.

## 💾 Backup do banco (Google Drive)

O banco é um único arquivo SQLite (`db/bobotinho.db`). O script `scripts/backup.py` faz uma cópia consistente (mesmo com o bot rodando), confere a integridade, compacta, guarda as últimas 7 cópias em `db/backups/` e, se `BACKUP_REMOTE` estiver preenchido, envia para o Google Drive pelo [rclone](https://rclone.org). Só usa a biblioteca padrão do Python, então roda direto no servidor (fora do Docker).

1. Instale o rclone no servidor: `sudo -v ; curl https://rclone.org/install.sh | sudo bash`
2. Crie o acesso ao Drive com `rclone config`:
   - `n` (novo remote), nome `gdrive`, tipo `drive`;
   - `client_id`/`client_secret` em branco;
   - scope `drive.file` (o rclone só enxerga os arquivos que ele mesmo criou, não o resto do seu Drive);
   - em "Use web browser to automatically authenticate?" responda `n` (servidor sem navegador). Ele mostra um comando `rclone authorize "drive" "..."`: rode esse comando **no seu PC** (com o rclone instalado), faça login na conta Google e cole no servidor o token que aparecer.
3. No `.env`: `BACKUP_REMOTE=gdrive:bobotinho-backups`
4. Teste: `python3 scripts/backup.py` e confira a pasta `bobotinho-backups` no Drive.
5. Agende uma vez por dia (4h da manhã) com `crontab -e`:

```
0 4 * * * cd /caminho/do/bobotinho && /usr/bin/python3 scripts/backup.py >> db/backups/backup.log 2>&1
```

No Drive ficam as cópias dos últimos 30 dias (`BACKUP_REMOTE_KEEP_DAYS`).

**Restaurar:** pare o bot, baixe a cópia (`rclone copy gdrive:bobotinho-backups/bobotinho-AAAAMMDD-HHMMSS.db.gz db/backups/`), apague `db/bobotinho.db-wal` e `db/bobotinho.db-shm` se existirem e rode `gunzip -c db/backups/bobotinho-AAAAMMDD-HHMMSS.db.gz > db/bobotinho.db`.

## ▶️ Run 

### 🏠 Option 1: with `make`

```bash
$ make install
$ make run
```

### 🐋 Option 2: with `docker`

It is assumed that you have [**Docker**](https://www.docker.com/) installed.

```bash
$ docker --version
```

Otherwise, you can download and install Docker [**here**](https://docs.docker.com/get-docker/).

```bash
$ docker build -t bobotinho .
$ docker run --env-file=.env bobotinho
```

### 🐳 Option 3: with `docker-compose`

It is assumed that you have [**Docker**](https://www.docker.com/) and **Docker Compose** installed.

```bash
$ docker --version
$ docker-compose --version
```

Otherwise, you can download and install Docker Compose [**here**](https://docs.docker.com/compose/install/).

```bash
$ docker-compose up
```

### 🎉 Use

Go to [twitch.tv/`DEV_NICK`](https://twitch.tv/) and send `%ping`.
