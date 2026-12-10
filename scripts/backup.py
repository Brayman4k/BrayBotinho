# -*- coding: utf-8 -*-
"""Backup do banco SQLite, com envio opcional para o Google Drive (ou outra nuvem) pelo rclone.

Uso (na raiz do projeto):  python3 scripts/backup.py

1. Faz uma cópia consistente do banco, mesmo com o bot rodando (API de backup do SQLite).
2. Confere a cópia (`PRAGMA integrity_check`) e compacta em .db.gz.
3. Mantém só as BACKUP_KEEP cópias mais recentes na pasta local.
4. Se BACKUP_REMOTE estiver definido (ex.: "gdrive:braybotinho-backups"), envia a cópia com
   `rclone copy` e apaga no destino as cópias com mais de BACKUP_REMOTE_KEEP_DAYS dias.

Variáveis (lidas do ambiente ou do .env):
    DATABASE_PATH            padrão: db/braybotinho.db
    BACKUP_DIR               padrão: db/backups
    BACKUP_KEEP              padrão: 7
    BACKUP_REMOTE            padrão: vazio (só backup local)
    BACKUP_REMOTE_KEEP_DAYS  padrão: 30

Sai com código 1 se algo falhar, para o cron/systemd registrar o erro.
Não importa o pacote `braybotinho`, então não precisa das variáveis da Twitch.
"""
from __future__ import annotations

import gzip
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "braybotinho-"
PREFIXES = (PREFIX, "bobotinho-")  # cópias de antes da troca de nome também entram na limpeza
SUFFIX = ".db.gz"


def load_dotenv(path: Path) -> None:
    """Lê o .env sem dependências; variáveis já definidas no ambiente têm prioridade."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ.setdefault(key.strip(), value)


def setting(name: str, default: str) -> str:
    return os.environ.get(name) or default


def log(message: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"{stamp} [backup] {message}", flush=True)


def snapshot(database: Path, backup_dir: Path) -> Path:
    if not database.exists():
        raise FileNotFoundError(f"banco não encontrado: {database}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    raw = backup_dir / f"{PREFIX}{stamp}.db"
    final = backup_dir / f"{PREFIX}{stamp}{SUFFIX}"

    source = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    target = sqlite3.connect(raw)
    try:
        source.backup(target)
        result = target.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"cópia corrompida: {result}")
    finally:
        target.close()
        source.close()

    with open(raw, "rb") as src, gzip.open(final, "wb", compresslevel=9) as dst:
        shutil.copyfileobj(src, dst)
    raw.unlink()
    return final


def rotate_local(backup_dir: Path, keep: int) -> list[Path]:
    # o nome tem a data, então a ordem é cronológica (as cópias com o nome antigo vêm antes das novas)
    backups = [b for prefix in reversed(PREFIXES) for b in sorted(backup_dir.glob(f"{prefix}*{SUFFIX}"))]
    removed = backups[:-keep] if keep > 0 else []
    for old in removed:
        old.unlink()
    return removed


def upload(file: Path, remote: str, keep_days: int) -> None:
    rclone = shutil.which("rclone")
    if not rclone:
        raise RuntimeError("BACKUP_REMOTE definido, mas o rclone não está instalado")
    subprocess.run([rclone, "copy", str(file), remote], check=True)
    if keep_days > 0:
        subprocess.run(
            [rclone, "delete", remote, "--min-age", f"{keep_days}d", "--include", f"{{{','.join(PREFIXES)}}}*{SUFFIX}"],
            check=True,
        )


def main() -> int:
    os.chdir(ROOT)
    load_dotenv(ROOT / ".env")
    database = Path(setting("DATABASE_PATH", "db/braybotinho.db"))
    backup_dir = Path(setting("BACKUP_DIR", "db/backups"))
    keep = int(setting("BACKUP_KEEP", "7"))
    remote = setting("BACKUP_REMOTE", "")
    remote_keep_days = int(setting("BACKUP_REMOTE_KEEP_DAYS", "30"))

    try:
        file = snapshot(database, backup_dir)
        log(f"cópia criada: {file} ({file.stat().st_size / 1024:.1f} KiB)")
        for old in rotate_local(backup_dir, keep):
            log(f"cópia local antiga removida: {old.name}")
        if remote:
            upload(file, remote, remote_keep_days)
            log(f"enviado para {remote}")
        else:
            log("BACKUP_REMOTE vazio: só backup local")
    except Exception as error:
        log(f"FALHOU: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
