# -*- coding: utf-8 -*-
"""Conexão com o banco SQLite (um arquivo local, sem servidor).

Uma única conexão é compartilhada pelo bot inteiro. As chamadas chegam tanto do loop
principal quanto de threads (`asyncio.to_thread`), então todo acesso passa por um lock.
"""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, Optional

from braybotinho.ext.config import config

__all__ = ("db", "Database", "to_db_datetime", "from_db_datetime")

SCHEMA_VERSION = 17

SCHEMA = """
CREATE TABLE IF NOT EXISTS channels (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    online      INTEGER NOT NULL DEFAULT 1,
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL,
    mc_server   TEXT
);

CREATE TABLE IF NOT EXISTS channel_disabled_commands (
    channel_id  TEXT NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    command     TEXT NOT NULL,
    PRIMARY KEY (channel_id, command)
);

CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    last_message  TEXT NOT NULL DEFAULT '',
    last_channel  TEXT NOT NULL DEFAULT '',
    last_color    TEXT NOT NULL DEFAULT '',
    created_on    TEXT NOT NULL,
    updated_on    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_name ON users(name);

CREATE TABLE IF NOT EXISTS cookies (
    user_id     TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    daily       INTEGER NOT NULL DEFAULT 1,
    stocked     INTEGER NOT NULL DEFAULT 0,
    streak      INTEGER NOT NULL DEFAULT 0,
    count       INTEGER NOT NULL DEFAULT 0,
    donated     INTEGER NOT NULL DEFAULT 0,
    received    INTEGER NOT NULL DEFAULT 0,
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dungeons (
    user_id     TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    main_class  TEXT NOT NULL,
    sub_class   TEXT NOT NULL DEFAULT '',
    wins        INTEGER NOT NULL DEFAULT 0,
    defeats     INTEGER NOT NULL DEFAULT 0,
    level       INTEGER NOT NULL DEFAULT 1,
    experience  INTEGER NOT NULL DEFAULT 0,
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_settings (
    user_id    TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    badge      TEXT,
    block      INTEGER,
    city       TEXT,
    unmention  INTEGER,
    premium    INTEGER,
    team       TEXT
);

CREATE TABLE IF NOT EXISTS user_colors (
    user_id   TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    position  INTEGER NOT NULL,
    color     TEXT NOT NULL,
    PRIMARY KEY (user_id, position)
);

-- status de AFK (só existe enquanto o usuário está ausente)
CREATE TABLE IF NOT EXISTS afk_status (
    user_id     TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    online      INTEGER NOT NULL DEFAULT 1,
    alias       TEXT NOT NULL DEFAULT '',
    message     TEXT NOT NULL DEFAULT '',
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pets (
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    name        TEXT NOT NULL DEFAULT '',
    specie      TEXT NOT NULL,
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL,
    PRIMARY KEY (user_id, position)
);

-- lembretes entregues na próxima vez que o usuário falar no chat
CREATE TABLE IF NOT EXISTS reminders (
    user_id       TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    position      INTEGER NOT NULL,
    from_user_id  TEXT NOT NULL,
    message       TEXT NOT NULL DEFAULT '',
    created_on    TEXT NOT NULL,
    updated_on    TEXT NOT NULL,
    PRIMARY KEY (user_id, position)
);

-- lembretes com hora marcada (antes ficavam no Redis)
CREATE TABLE IF NOT EXISTS scheduled_reminders (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    to_user_id    TEXT NOT NULL,
    from_user_id  TEXT NOT NULL,
    message       TEXT NOT NULL DEFAULT '',
    remind_at     TEXT NOT NULL,
    created_on    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scheduled_reminders_remind_at ON scheduled_reminders(remind_at);

-- quem já usou %penis / %boga (só essas pessoas entram no %rankpenis / %rankboga)
CREATE TABLE IF NOT EXISTS ranking_participants (
    kind        TEXT NOT NULL,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_on  TEXT NOT NULL,
    PRIMARY KEY (kind, user_id)
);

-- casa de Hogwarts escolhida pelo quiz do %chapeu (channel: onde fez o quiz)
CREATE TABLE IF NOT EXISTS hogwarts_houses (
    user_id     TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    house       TEXT NOT NULL,
    channel     TEXT NOT NULL DEFAULT '',
    created_on  TEXT NOT NULL
);

-- %aura: o saldo de cada pessoa, somando os pontos de cada dia (o dia só conta uma vez)
CREATE TABLE IF NOT EXISTS aura (
    user_id     TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    total       INTEGER NOT NULL DEFAULT 0,
    last_day    TEXT NOT NULL DEFAULT '',
    last_points INTEGER NOT NULL DEFAULT 0,
    updated_on  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS aura_channels (
    user_id     TEXT NOT NULL,
    channel     TEXT NOT NULL,
    PRIMARY KEY (user_id, channel)
);

-- em qual canal cada um usou o comando (o ranking padrão é o do canal; "geral" usa a tabela acima)
CREATE TABLE IF NOT EXISTS ranking_channel_participants (
    kind        TEXT NOT NULL,
    channel     TEXT NOT NULL,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_on  TEXT NOT NULL,
    PRIMARY KEY (kind, channel, user_id)
);

-- cada lado do casamento tem a sua linha, como era no DynamoDB
CREATE TABLE IF NOT EXISTS weddings (
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    partner_id  TEXT NOT NULL,
    divorced    INTEGER NOT NULL DEFAULT 0,
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL,
    PRIMARY KEY (user_id, position)
);

-- apoios ao bot, registrados à mão pelo dono com %addapoio (o valor nunca vai para o site)
CREATE TABLE IF NOT EXISTS supports (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    amount_cents  INTEGER NOT NULL,
    created_on    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS supports_created ON supports (created_on);

-- Pix da página /apoiar (v0.47.0): cada cobrança do Mercado Pago e se os cookies de presente já foram dados
CREATE TABLE IF NOT EXISTS pix_payments (
    ref          TEXT PRIMARY KEY,
    mp_id        TEXT,
    user_id      TEXT NOT NULL,
    login        TEXT NOT NULL,
    cents        INTEGER NOT NULL,
    cookies      INTEGER NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending',
    created_on   TEXT NOT NULL,
    credited_on  TEXT
);
CREATE INDEX IF NOT EXISTS pix_payments_user ON pix_payments (user_id, created_on);

-- painel do streamer (v0.38.0): categorias desligadas, limites por comando e uso diário de cada comando
CREATE TABLE IF NOT EXISTS channel_disabled_categories (
    channel_id  TEXT NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    category    TEXT NOT NULL,
    PRIMARY KEY (channel_id, category)
);
CREATE TABLE IF NOT EXISTS channel_command_limits (
    channel_id  TEXT NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    command     TEXT NOT NULL,
    cooldown    INTEGER NOT NULL DEFAULT 0,
    daily_max   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (channel_id, command)
);
CREATE TABLE IF NOT EXISTS command_usage (
    channel_id  TEXT NOT NULL,
    command     TEXT NOT NULL,
    day         TEXT NOT NULL,
    count       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (channel_id, command, day)
);
CREATE INDEX IF NOT EXISTS command_usage_day ON command_usage (day);
-- mensagens no chat de cada canal por pessoa e por dia (v0.41.0), para as estatísticas do painel
CREATE TABLE IF NOT EXISTS chat_messages (
    channel_id  TEXT NOT NULL,
    user_id     TEXT NOT NULL,
    day         TEXT NOT NULL,
    name        TEXT NOT NULL,
    count       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (channel_id, user_id, day)
);
CREATE INDEX IF NOT EXISTS chat_messages_day ON chat_messages (channel_id, day);

-- centímetros comprados na %loja (v0.46.0), somados ao %penis, %biceps e %boga de cada um
-- comandos usados por pessoa, por canal e por dia (v0.51.0), para o ranking de fãs (%fãs)
CREATE TABLE IF NOT EXISTS fan_uses (
    channel_id  TEXT NOT NULL,
    user_id     TEXT NOT NULL,
    day         TEXT NOT NULL,
    name        TEXT NOT NULL,
    count       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (channel_id, user_id, day)
);
CREATE INDEX IF NOT EXISTS fan_uses_day ON fan_uses (day);

-- %dbd (v0.50.0): fotos das estatísticas da Steam de cada perfil, guardadas quando mudam, para o hoje e a semana
CREATE TABLE IF NOT EXISTS dbd_snapshots (
    steam_id  TEXT NOT NULL,
    taken_on  TEXT NOT NULL,
    stats     TEXT NOT NULL,
    PRIMARY KEY (steam_id, taken_on)
);

CREATE TABLE IF NOT EXISTS size_bonus (
    user_id  TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind     TEXT NOT NULL,
    cm       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, kind)
);

-- comandos personalizados de cada canal (v0.39.0), criados no painel ou com %addcmd
CREATE TABLE IF NOT EXISTS custom_commands (
    channel_id  TEXT NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    response    TEXT NOT NULL,
    cooldown    INTEGER NOT NULL DEFAULT 5,
    mod_only    INTEGER NOT NULL DEFAULT 0,
    uses        INTEGER NOT NULL DEFAULT 0,
    created_by  TEXT NOT NULL DEFAULT '',
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL,
    PRIMARY KEY (channel_id, name)
);

-- mensagens automáticas de cada canal (v0.40.0): o bot manda a mensagem a cada tantos minutos
CREATE TABLE IF NOT EXISTS timers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id  TEXT NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    message     TEXT NOT NULL,
    interval    INTEGER NOT NULL DEFAULT 15,
    min_lines   INTEGER NOT NULL DEFAULT 5,
    live_only   INTEGER NOT NULL DEFAULT 1,
    enabled     INTEGER NOT NULL DEFAULT 1,
    created_on  TEXT NOT NULL,
    updated_on  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS timers_channel ON timers (channel_id);

-- sugestões do %suggest e bugs do %bug (antes iam só para um webhook do Discord); kind: "sugestao" ou "bug"
CREATE TABLE IF NOT EXISTS suggestions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    kind        TEXT NOT NULL DEFAULT 'sugestao',
    user_id     TEXT NOT NULL,
    name        TEXT NOT NULL,
    channel     TEXT NOT NULL DEFAULT '',
    content     TEXT NOT NULL,
    read        INTEGER NOT NULL DEFAULT 0,
    created_on  TEXT NOT NULL
);

-- a visita do dia do jogo PetPat em cada canal (%petpat); só as de hoje e de ontem, as outras são apagadas
CREATE TABLE IF NOT EXISTS petpat_visits (
    day         TEXT NOT NULL,
    channel_id  TEXT NOT NULL,
    until       REAL NOT NULL,              -- segundos desde 1970
    ended       INTEGER NOT NULL DEFAULT 0, -- já acabou, com gente bastante
    PRIMARY KEY (day, channel_id)
);

-- os carinhos contados até a v0.57.0
DROP TABLE IF EXISTS petpat_pats;

-- quem conversou enquanto a visita estava no chat; apagado assim que o jogo fica sabendo
CREATE TABLE IF NOT EXISTS petpat_people (
    day         TEXT NOT NULL,
    channel_id  TEXT NOT NULL,
    user_id     TEXT NOT NULL,
    PRIMARY KEY (day, channel_id, user_id)
);

-- perfil no site (v0.62.0): a escolha de quem deixou o perfil privado ou aberto. Fica fora do user_settings porque
-- a ficha inteira é regravada quando a pessoa usa um comando, e a escolha feita no site poderia se perder
CREATE TABLE IF NOT EXISTS profile_privacy (
    user_id     TEXT PRIMARY KEY,
    private     INTEGER NOT NULL,
    updated_on  TEXT NOT NULL
);

-- o que a pessoa escolhe na página do perfil (v0.63.0): o avatar da dungeon (JSON) e as contas de jogos.
-- valorant e dbd_steam_id: NULL = nunca escolheu (vale a conta salva no canal dela), '' = tirou do perfil
CREATE TABLE IF NOT EXISTS profile_choices (
    user_id       TEXT PRIMARY KEY,
    avatar        TEXT,
    valorant      TEXT,
    dbd_steam_id  TEXT,
    updated_on    TEXT NOT NULL
);

-- conquistas ganhas (v0.65.0): ficam mesmo que o número volte atrás (models/achievements.py)
CREATE TABLE IF NOT EXISTS achievements (
    user_id      TEXT NOT NULL,
    key          TEXT NOT NULL,
    unlocked_on  TEXT NOT NULL,
    PRIMARY KEY (user_id, key)
);
-- como a aura e o XP da dungeon terminaram cada dia em que mudaram (v0.65.0), para o gráfico do perfil
CREATE TABLE IF NOT EXISTS profile_history (
    user_id  TEXT NOT NULL,
    day      TEXT NOT NULL,
    aura     INTEGER,
    xp       INTEGER,
    PRIMARY KEY (user_id, day)
);
"""


def to_db_datetime(value: Optional[datetime]) -> Optional[str]:
    """Datas são gravadas como texto ISO 8601 em UTC, sem fuso (ordenáveis como texto)."""
    if value is None:
        return None
    return value.replace(tzinfo=None).isoformat(timespec="microseconds")


def from_db_datetime(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    return datetime.fromisoformat(value)



LEGACY_NAME = "bobotinho.db"  # nome do arquivo antes da troca de nome do bot (v0.20.0)


def move_legacy_database(path: Path) -> None:
    """Se o banco novo ainda não existe mas o antigo (db/bobotinho.db) sim, renomeia o antigo e os arquivos do WAL."""
    legacy = path.with_name(LEGACY_NAME)
    if path.exists() or not legacy.exists() or path.name == LEGACY_NAME:
        return
    for suffix in ("", "-wal", "-shm"):
        old = legacy.with_name(LEGACY_NAME + suffix)
        if old.exists():
            old.rename(path.with_name(path.name + suffix))

class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            with self._lock:
                if self._conn is None:
                    self._conn = self._connect()
        return self._conn

    def _connect(self) -> sqlite3.Connection:
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            move_legacy_database(Path(self.path))
        conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        conn.executescript(SCHEMA)
        if version < 2:
            # quem já estava nos rankings entra no do último canal em que falou
            conn.execute(
                "INSERT OR IGNORE INTO ranking_channel_participants (kind, channel, user_id, created_on) "
                "SELECT r.kind, u.last_channel, r.user_id, r.created_on FROM ranking_participants r "
                "JOIN users u ON u.id = r.user_id WHERE u.last_channel != ''"
            )
        # colunas novas: o time do %saveteam e o servidor de Minecraft do %setmc (v0.27.0);
        # quem pode começar jogos no canal (v0.38.0); o Riot ID do %setvalorant (v0.48.0)
        for table, column, definition in (
            ("user_settings", "team", "TEXT"),
            ("channels", "mc_server", "TEXT"),
            ("channels", "games_everyone", "INTEGER NOT NULL DEFAULT 0"),
            ("channels", "valorant_id", "TEXT"),  # Riot ID do streamer para o %valorant (v0.48.0)
            ("channels", "valorant_smurf_id", "TEXT"),  # conta secundária, para o %valorantsmurf (v0.49.0)
            ("channels", "dbd_steam_id", "TEXT"),  # Steam ID do streamer para o %dbd (v0.50.0)
            ("profile_choices", "valorant_smurf", "TEXT"),  # a smurf no perfil do site (v0.64.0), como a coluna valorant
            ("profile_choices", "title", "TEXT"),  # a conquista escolhida como título do perfil (v0.65.0)
            ("channels", "language", "TEXT NOT NULL DEFAULT 'pt'"),  # língua das respostas (v0.55.0)
        ):
            if column not in [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return conn

    def execute(self, sql: str, params: Any = ()) -> sqlite3.Cursor:
        with self._lock:
            return self.conn.execute(sql, params)

    def fetchone(self, sql: str, params: Any = ()) -> Optional[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, params).fetchone()

    def fetchall(self, sql: str, params: Any = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, params).fetchall()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = self.conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            else:
                conn.execute("COMMIT")

    def backup(self, destination: str) -> None:
        """Cópia consistente do banco, mesmo com o bot rodando."""
        Path(destination).parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            target = sqlite3.connect(destination)
            try:
                self.conn.backup(target)
            finally:
                target.close()

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None


db = Database(config.database_path)
