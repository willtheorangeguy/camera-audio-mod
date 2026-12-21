# Architecture

## Overview

The recorder writes video independently. The moderator reads settled clips and routes every decision through one file-handling engine.

```mermaid
flowchart LR
    Recorder --> MKV --> Engine
    Engine --> Probe[FFprobe and FFmpeg] --> VAD
    VAD -->|Speech| Whisper --> Policy
    VAD -->|Silence| Engine
    Policy --> Engine
    Engine --> SQLite
    Engine --> Quarantine
    Dashboard --> Engine
```

## Data flow

The sibling camera-scripts repository uses stream copy, optional first audio, 60-second clock-aligned Matroska segments and names like living_2026-01-02_01-02-03.mkv. Its organizer moves yesterday's files into YYYY-MM-DD at 00:05. Cleanup runs at 03:30 with up to 15 minutes of jitter and recursively removes expired MKVs and MP4s. These are repository defaults. Verify the installed units with systemctl cat. No camera passwords or RTSP connections are needed.

One process owns a local SQLite WAL database. Polling by mtime catches nested folders and backfill. Set lookback_hours for historical processing and leave metadata_days longer than that window. Keep backfill in dry-run. Jobs are idempotent for renames within the same filesystem using device, inode, size and nanosecond mtime. A copy, remount with new device numbers, edit or metadata purge can permit reprocessing. Recording times use the local clock encoded in the filename, falling back to mtime. Use the recorder's timezone. A DST fold can be ambiguous.

## Components

### Engine

The engine coordinates workers and SQLite. The `jobs` table stores identity, path, camera, timestamps, status, attempts, policy revision, scores, action and expiry. A durable intent precedes a file operation. Recovery holds an interrupted move for review.

### Inference

The pipeline reads mono PCM, detects speech and requests timestamped segments from a persistent Whisper process. Moderation layers return evidence for the configured policy. Only the engine can apply a file action.

### Web service

The dashboard and [HTTP API](api.md) use the same engine. Administrative writes share its lock. A revision check rejects stale settings.

## Directory layout

```text
camaudiomod/
  app.py          Dashboard, authentication and metrics
  config.py       YAML validation and overrides
  engine.py       Job queue, file actions and recovery
  pipeline.py     Audio processing and policy decisions
  launch.py       Whisper service entry point
  server.py       Backend startup checks
  static/         Dashboard assets
  templates/      Dashboard markup
deploy/           Installation, model setup and monitoring
systemd/          Native service units
tests/            Disposable recording tests
```
