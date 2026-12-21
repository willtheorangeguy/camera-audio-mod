# Integration

The sibling camera-scripts repository uses stream copy, optional first audio, 60-second clock-aligned Matroska segments and names like living_2026-01-02_01-02-03.mkv. Its organizer moves yesterday's files into YYYY-MM-DD at 00:05. Cleanup runs at 03:30 with up to 15 minutes of jitter and recursively removes expired MKVs and MP4s. These are repository defaults. Verify the installed units with systemctl cat. No camera passwords or RTSP connections are needed.

One process owns a local SQLite WAL database. Polling by mtime catches nested folders and backfill. Set lookback_hours for historical processing and leave metadata_days longer than that window. Keep backfill in dry-run. Jobs are idempotent for renames within the same filesystem using device, inode, size and nanosecond mtime. A copy, remount with new device numbers, edit or metadata purge can permit reprocessing. Recording times use the local clock encoded in the filename, falling back to mtime. Use the recorder's timezone. A DST fold can be ambiguous.


## Application layout

The `camaudiomod` package separates inference and policy decisions in `pipeline.py` from SQLite tracking and file operations in `engine.py`. The dashboard and monitoring routes live in `app.py`. A separate service keeps Whisper loaded between clips.
