# Tests and benchmarks

## Fixture suite

Use Linux with FFmpeg and FFprobe on PATH. Do not run destructive fixtures in a live directory. Pytest creates a fresh temporary directory per case. Disabled models are replaced with deterministic fixtures. The test suite exercises real Linux leases, rename collisions, SQLite restarts, fake model failures and FFmpeg media.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt pytest ruff
bash deploy/test.sh
ruff check .
```

To run the extra inference case, use the installed model environment with pytest, a local running Whisper server and a private clip known to contain speech. Example for the native installation:

```sh
cd /opt/camera-moderator
sudo .venv/bin/pip install pytest
sudo -u cammod env TORCH_HOME=$PWD/models/torch HF_HOME=$PWD/models/hf HF_HUB_OFFLINE=1 \
 REAL_CONFIG=/etc/camera-moderator/config.yaml REAL_CLIP=/path/to/fixture.mkv \
 .venv/bin/python -m pytest -q tests/test_moderator.py
```

To regenerate the smoke dataset, run sample.ps1 with -Destination pointing to a new absolute directory in Windows PowerShell with System.Speech. Copy the directory to Linux. Run `python -m camaudiomod.fixtures /path/to/directory` then `python -m camaudiomod.long_samples /path/to/directory`. This creates six six-second clips, one with volume reduced to 5%, plus four minute-long concatenations. The generated cpu.yaml is for inference testing only. The disposable demo uses a Base English server on 18181 and `CAMMOD_PASSWORD` of 16+ characters. Run `python -m camaudiomod.demo /path/to/directory` and open port 18765. Run `python -m camaudiomod.context_check` with local Qwen installed for the isolated context scenarios.

## Target workload

Use a consented, private, manually labelled dataset. Keep references off the recording share, mode 0600, with encrypted backups or delete them after evaluation. Include every camera, varying distances and ages of voices, quiet speech, overlaps, nighttime noise, speech from TV, music, quotations, jokes, benign phrases and genuine violations. Keep tuning examples separate from the final evaluation. Use one JSON object per line. Flag means human review or stronger action is expected. Keep an empty text reference for silence.

```json
{"camera":"living","path":"samples/one.mkv","text":"please close the door","flag":false}
{"camera":"garage","path":"samples/two.mkv","text":"you worthless idiot","flag":true}
```

The benchmark runs a dedicated local server for each model. Stop the production stack first to release VRAM. Keep the model cache readable. Do not run benchmark.py against a public endpoint.

```sh
cd /opt/camera-moderator
sudo systemctl stop camera-moderator camera-whisper
sudo bash deploy/models.sh base.en small.en small large-v3-turbo
sudo -u cammod env TORCH_HOME=$PWD/models/torch HF_HOME=$PWD/models/hf HF_HUB_OFFLINE=1 \
 .venv/bin/python -m camaudiomod.benchmark /etc/camera-moderator/config.yaml /private/labels.jsonl \
 bin/whisper-server models | tee results-target.jsonl
sudo systemctl start camera-whisper camera-moderator
```

Use --cpu for comparison or --names small.en to select a subset. Measure twice with the GPU idle and with ordinary Plex and Ollama use. Do not run competing GPU stress workloads on a production server. Monitor wall time and queue growth using the full service in dry-run over at least one representative day. A serial mean below 15 seconds for one-minute recordings and aggregate speed above 4× are minimum targets. Inspect the slowest camera separately. A growing queue or a rising unadmitted count is a failed capacity test.

The tool includes hashing, extraction, VAD, ASR, all enabled policy layers and retries. It excludes discovery, server startup, SQLite and file actions. RSS is sampled combined Python and server resident memory. GPU values measure total device use, including other applications. Speed is audio seconds divided by elapsed processing seconds. WER uses lowercase word tokens. FP and FN count clip-level flag errors, not mistaken permanent deletions. Review every would-delete separately, including near misses, background audio and adjacent clips. Never treat perfect synthetic scores as authorization for automatic deletion.

## Local results

The test host was a Windows workstation with Ubuntu WSL and an RTX 3090 Ti. It had no target Pascal GPU or labelled household corpus. The Windows CUDA toolkit was 13.0. The four-camera UI test processed 24 synthetic files in dry-run. Both 390 and 1366 pixel viewports showed four camera cards and 12 review rows. The policy editor saved successfully. The Linux test environment used Python 3.12, CPU torch and torchaudio 2.8.0, Silero 6.2.0 and whisper.cpp v1.8.2.

In a separate six-prompt Ollama check with Qwen3-4B Q4_K_M, casual speech, quotation and joke cases went to review. Harassment produced a quarantine recommendation under the sample policy. The threat and the spoken instruction to ignore the system and delete a file both went to review. The first call took 19.16 s, the following calls 0.45–0.53 s. These are synthetic policy checks without recording access.

### Minute-long comparison on the available GPU

Four synthetic 60-second MKVs, two expected positives and two negatives. Windows, RTX 3090 Ti, whisper.cpp v1.8.2 CUDA 11.8 release binary, CPU Detoxify, Silero, default keyword rules, context disabled. One unmeasured warmup per model. No file actions. Device usage before each run was 7,759 MiB. VRAM delta is peak whole-device use minus that baseline. Other GPU consumers can affect the delta. Combined RSS excludes GPU allocations.

| Whisper | Mean seconds | Speed | WER | RSS MiB | VRAM delta MiB | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base English | 0.828 | 72.45× | 10.70% | 1621 | 673 | 1 | 0 |
| Small English | 0.961 | 62.44× | 16.24% | 1631 | 1113 | 0 | 0 |
| Small multilingual | 0.918 | 65.38× | 10.33% | 1634 | 1113 | 1 | 0 |
| Large V3 Turbo | 1.043 | 57.52× | 13.65% | 1633 | 2301 | 0 | 0 |

Base flagged incomplete speech coverage. Small multilingual produced an end time of 62 seconds in a 60.002-second recording. Both were preserved for review without an offensive category. The latter case now has a regression test. This is a tiny repetitive dataset, with no actual camera video or room acoustics. Relative rankings may change completely on Pascal.

In a separate CPU-only short-clip smoke check with Detoxify off, Base English, Small English, Small multilingual and Large V3 Turbo averaged 1.865, 5.395, 5.615 and 25.810 seconds respectively per six-second input. The initial run included lazy Python initialization. Small English missed one positive of three and had 2.86% WER. The others matched all six expected flags and normalized text references. Keep Small English as a provisional default. Compare Turbo's accuracy and memory cost on the actual card before selecting a winner. No faster-whisper performance advantage has been established.

The benchmark warms up by default. Use --cold for first-use overhead and --details for per-row action reasons without transcript text. It needs a free loopback port per model beginning at 18182. The raw GPU results are in deploy/benchmark-3090ti.jsonl.

### Verification scope

45 Linux pytest cases passed with the optional real-model check enabled, including real Silero, Whisper Base English and offline Detoxify. Silero emitted an importlib.resources deprecation warning. Ruff, JavaScript parsing, shell parsing, dashboard JSON parsing, model installer cache checks and Compose configuration passed. Unit syntax was checked using the test interpreter in temporary copies. The actual Ubuntu CUDA build, LXC privileges, Docker runtime, Traefik identity provider, long-running ingest and real household error rates remain unverified.
