# Getting started

Start with a disposable copy of a completed MKV clip.

1. Follow [Installation](installation.md) to install the Linux services and local models.
2. Before starting the services, edit `/etc/camera-moderator/config.yaml`. Keep one camera in `cameras` and set its root to the fixture directory. Give cammod read access.
3. Keep `mode: dry-run`, `allow_delete: false` and `expiry_days: 0`. Ensure the fixture is older than the settle period and within the lookback window.
4. Start both services. Open the dashboard at <http://127.0.0.1:8765/> through a local connection or SSH tunnel. Check the queue, processing log and review history.
5. Compare decisions against [labelled examples](testing.md) before considering [write permissions](deployment.md).

Existing recorder retention still applies to flagged files. Preserve important evidence separately.
