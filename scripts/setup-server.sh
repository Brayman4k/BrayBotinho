#!/usr/bin/env bash
# Prepara o VPS (Ubuntu 24.04) para o BrayBotinho. Roda como root, uma vez.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

APP=/opt/braybotinho
REPO=https://github.com/Brayman4k/BrayBotinho.git

echo "== pacotes"
apt-get update -q
apt-get install -y -q python3 python3-venv python3-pip git sqlite3 ufw unattended-upgrades

echo "== fuso horário"
timedatectl set-timezone America/Sao_Paulo || true

echo "== swap de 1 GB (reserva de memória)"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 1G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
sysctl -w vm.swappiness=10 >/dev/null
echo 'vm.swappiness=10' > /etc/sysctl.d/99-swappiness.conf

echo "== usuário do bot (sem senha e sem login)"
id bot >/dev/null 2>&1 || useradd --system --create-home --home-dir /home/bot --shell /usr/sbin/nologin bot

echo "== código"
if [ -d "$APP/.git" ]; then
  git -C "$APP" pull --ff-only
else
  git clone "$REPO" "$APP"
fi
mkdir -p "$APP/db"
chown -R bot:bot "$APP"

echo "== ambiente Python"
sudo -u bot python3 -m venv "$APP/.venv"
sudo -u bot "$APP/.venv/bin/pip" install -q --upgrade pip
sudo -u bot "$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"

echo "== serviço"
cat > /etc/systemd/system/braybotinho.service <<'UNIT'
[Unit]
Description=BrayBotinho (bot da Twitch)
After=network-online.target
Wants=network-online.target

[Service]
User=bot
Group=bot
WorkingDirectory=/opt/braybotinho
EnvironmentFile=/opt/braybotinho/.env
Environment=PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
ExecStart=/opt/braybotinho/.venv/bin/python -m braybotinho
# SIGINT = Ctrl+C: o bot fecha direito e grava o que está pendente
KillSignal=SIGINT
TimeoutStopSec=30
Restart=always
RestartSec=10
# proteções
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/braybotinho

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable braybotinho.service

echo "== backup diário do banco (04h, guarda as 7 últimas cópias em db/backups)"
cat > /etc/systemd/system/braybotinho-backup.service <<'UNIT'
[Unit]
Description=Backup do banco do BrayBotinho

[Service]
Type=oneshot
User=bot
Group=bot
WorkingDirectory=/opt/braybotinho
# envio para o Drive desligado até o rclone ser configurado
Environment=BACKUP_REMOTE=
ExecStart=/opt/braybotinho/.venv/bin/python scripts/backup.py
UNIT
cat > /etc/systemd/system/braybotinho-backup.timer <<'UNIT'
[Unit]
Description=Backup diário do banco do BrayBotinho

[Timer]
OnCalendar=*-*-* 04:00:00
Persistent=true
RandomizedDelaySec=10min

[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable braybotinho-backup.timer

echo "== firewall: só SSH entra"
ufw allow OpenSSH
ufw --force enable

echo "== SSH só com chave"
cat > /etc/ssh/sshd_config.d/90-braybotinho.conf <<'SSHD'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
SSHD
systemctl reload ssh || systemctl reload sshd || true

echo "== pronto (o bot ainda não foi ligado: falta copiar .env, tokens e banco)"
python3 --version
free -h | head -2
