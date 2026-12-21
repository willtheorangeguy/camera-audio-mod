# FAQ

## Do I need the recorder's camera credentials?

No. The service reads completed MKVs from local directories. It never opens a camera stream. Check the [recorder integration](architecture.md) for filenames and retention.

## Can I test without a GPU?

Yes. The [quickstart](quickstart.md) uses synthetic media and a deterministic speech result. For a real CPU benchmark, use `--cpu`. To run the installed server on CPU, set `asr.gpu_required` to `false` and restart both services. The native build script still requires CUDA.

## Why can a clean clip appear in review?

A gap between VAD and Whisper timing, an end time beyond the recording, or low confidence can trigger review without an offensive category. Compare the reason and scores in the dashboard. The [benchmark results](testing.md) include examples.

## Will a hold protect a clip from camera-scripts cleanup?

No. Holds apply to this application. The independent cleanup job still sees files in the recording tree. Preserve evidence outside that tree before retention runs.

## Does switching modes apply yesterday's proposed deletions?

Completed dry runs stay completed. Queued jobs can run under the new configuration. Stop the service and check the queue, current lookback and [expiry settings](configuration.md) before changing modes.

## Where are transcripts stored?

The application processes text in memory. SQLite stores segment times, confidence values and rule matches. Protect database backups and disable request body logging on local inference services.
