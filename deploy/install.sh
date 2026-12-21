#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if (( EUID )); then echo "Run with sudo"; exit 1; fi
apt-get update
apt-get install -y python3-venv python3-dev build-essential cmake git curl ffmpeg libgomp1 acl openssl
id cammod >/dev/null 2>&1 || useradd -r -M -d /var/lib/camera-moderator -s /usr/sbin/nologin cammod
prefix=/opt/camera-moderator
install -d "$prefix"/{deploy,tests,camaudiomod/templates,camaudiomod/static}
install -m644 camaudiomod/*.py "$prefix/camaudiomod/"
install -m644 tests/*.py "$prefix/tests/"
install -m644 *.txt example.yaml "$prefix/"
install -m644 camaudiomod/templates/* "$prefix/camaudiomod/templates/"
install -m644 camaudiomod/static/* "$prefix/camaudiomod/static/"
install -m755 deploy/*.sh "$prefix/deploy/"
install -d -o cammod -g cammod -m700 /var/lib/camera-moderator /etc/camera-moderator
if [[ ! -e /etc/camera-moderator/config.yaml ]]; then
 install -o cammod -g cammod -m600 example.yaml /etc/camera-moderator/config.yaml
fi
if [[ ! -e /etc/camera-moderator.env ]]; then
 (umask 077; echo "CAMMOD_PASSWORD=$(openssl rand -hex 24)" > /etc/camera-moderator.env)
fi
install -m644 systemd/*.service /etc/systemd/system/
install -m644 deploy/camera-moderator.conf /etc/tmpfiles.d/
systemd-tmpfiles --create /etc/tmpfiles.d/camera-moderator.conf
systemctl daemon-reload
cd "$prefix"
python3 -m venv .venv
.venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu torchaudio==2.8.0+cpu
.venv/bin/pip install -r requirements.txt -r models.txt
.venv/bin/pip check
bash deploy/build-whisper.sh
bash deploy/models.sh
echo 'Installed, services remain stopped. Review config and ACLs before starting.'
