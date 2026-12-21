# Getting started

Run the service against one generated video on a fresh Ubuntu 24.04 host. The clip has no audio track. It checks discovery, job tracking and the dashboard without capturing a conversation. Use the [quickstart](quickstart.md) for a test without CUDA.

## Prerequisites

Use Bash, Python 3.12, systemd and a Pascal-compatible driver with CUDA Toolkit 12.9. Check the [host requirements](installation.md) before installing. Use a fresh host without an existing moderator configuration.

```bash
python3 --version
nvidia-smi
/usr/local/cuda-12.9/bin/nvcc --version
```

## Install

```bash
sudo apt-get update
sudo apt-get install -y git
git clone https://github.com/willtheorangeguy/camera-audio-mod.git
cd camera-audio-mod
sudo bash deploy/install.sh
```

Expect the installer to leave both services stopped. It downloads model weights and generates the dashboard password.

## First run

Create a disposable recording directory outside the live recording tree.

```bash
sudo install -d -m 700 -o cammod -g cammod /var/lib/camera-fixture
sudo -u cammod ffmpeg -n -v error -f lavfi -i color=size=320x180:rate=5 \
  -t 5 -c:v ffv1 /var/lib/camera-fixture/sample.mkv
sudoedit /etc/camera-moderator/config.yaml
```

Replace the entire `cameras` mapping and edit these existing top-level values. Leave the other settings in place.

```yaml
cameras:
  sample:
    root: /var/lib/camera-fixture
mode: dry-run
allow_delete: false
expiry_days: 0
settle_seconds: 5
```

Start Whisper first. Wait for its health response to show `ok` before starting the moderator.

```bash
sudo systemctl start camera-whisper
curl -fsS --retry 15 --retry-connrefused --retry-delay 2 http://127.0.0.1:8181/health
sudo systemctl start camera-moderator
curl -fsS --retry 15 --retry-connrefused --retry-delay 2 http://127.0.0.1:8765/health
```

Read the generated password in a private terminal with `sudo cat /etc/camera-moderator.env`. Open <http://127.0.0.1:8765/> on the host or through an SSH tunnel. Sign in as `admin`. Allow one scan interval, then find `sample.mkv` in the processing log.

## What just happened

The engine discovered a settled MKV. FFprobe found video without audio, so the job recorded `keep` with reason `no audio`. The original file remains in place. This check does not measure speech recognition.

## Next steps

Stop the fixture service with `sudo systemctl stop camera-moderator camera-whisper`. Restore the normal settle period of 100 seconds before changing camera roots. Follow [Testing](testing.md) for a speech sample and [Installation](installation.md) for recording permissions.
