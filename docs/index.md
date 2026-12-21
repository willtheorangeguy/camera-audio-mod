# Camera Audio Mod

Camera Audio Mod reviews speech in completed security camera clips. It reads MKVs already written by your recorder, so you can run it without sharing camera credentials. Start in dry-run to see which decisions need review.

## Key features

- Skip silent audio and transcribe speech with timestamps.
- Apply phrase rules, toxicity thresholds and optional local context checks.
- Review uncertain clips and indications of harm in the dashboard.
- Track processing across camera folders and same-filesystem moves.
- Monitor backlog, errors and GPU usage with Prometheus.

## Quick start

From a checkout with the [fixture environment](quickstart.md) active, run a dry-run test.

```bash
python -m pytest -q tests/test_moderator.py::test_dry_duplicate_restart
```

A pass confirms the test clip survived a proposed deletion and a restart. For a live service, follow [Getting started](getting-started.md).

## Where to next

<div class="grid cards" markdown>

- **[Install the service](installation.md)**

    Check storage, Linux permissions and GPU requirements.

- **[Configure a policy](configuration.md)**

    Adjust detection rules and understand when a clip stays in place.

- **[Operate the dashboard](usage.md)**

    Read the queue and review a proposed action.

- **[Evaluate accuracy](testing.md)**

    Compare decisions with labelled recordings and measure throughput.

</div>

## Support

Use [troubleshooting](troubleshooting.md) first. If the problem persists, [open an issue](https://github.com/willtheorangeguy/camera-audio-mod/issues/new). Include the error class and software versions. Keep recordings, transcripts, passwords and private paths out of public reports.
