# Limitations

Use the following checks when deciding whether a deployment can graduate from dry-run.

## Hardware and throughput

The [recorded measurements](testing.md) cover an RTX 3090 Ti and CPU fixtures. Sustained throughput on a Pascal GPU shared with Plex or Ollama remains unverified. Run a labelled comparison and a full day of four-camera dry-run processing. Check queue age as well as mean latency.

## Accuracy and attribution

Repeated synthetic sentences cannot establish household error rates. Measure quiet and overlapping speakers, background television and local vocabulary per camera. Exact phrases can cross adjacent clips. Fuzzy matching and model classification use a single clip. A word split by the recorder can be missed.

## Storage and recovery

File identity assumes a stable filesystem. Copies and remounts can reintroduce completed clips. Rehearse the [recovery procedure](deployment.md) on a matching filesystem, including lease contention and a restore destination that already exists.

## Scope

The implementation reads audio. It does not classify video frames, identify speakers or detect motion. The only supported transcription backend is whisper.cpp. No comparative faster-whisper results are available.
