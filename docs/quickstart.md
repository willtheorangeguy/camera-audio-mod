# Quickstart

Check the file-handling pipeline on Ubuntu 24.04 with a temporary MKV. This path needs no camera, GPU, model weights or service account.

## Set up the checkout

```bash
sudo apt-get update
sudo apt-get install -y git python3-venv ffmpeg
git clone https://github.com/willtheorangeguy/camera-audio-mod.git
cd camera-audio-mod
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt pytest
```

## Check a dry run

```bash
python -m pytest -q tests/test_moderator.py::test_dry_duplicate_restart
```

Expect `1 passed`. The test creates a disposable recording and uses a fixed speech result to trigger a proposed deletion. It restarts the engine, moves the recording into a dated directory and checks that the file still exists and the queue stays empty. It also checks that the database row contains no transcript.

For a live dashboard with a disposable recording, continue to [Getting started](getting-started.md). For speech accuracy, use the [real-model tests](testing.md).
