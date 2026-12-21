# HTTP API

The dashboard and monitoring tools use the same listener. Start with the read-only requests on the host. The default address is loopback. Keep authenticated traffic inside a trusted tunnel or behind TLS.

## Authentication

Basic authentication uses an allowed username and the shared `CAMMOD_PASSWORD`. Curl prompts for the password when given only a username. In OIDC mode, use the [trusted proxy](deployment.md) instead. Bad Basic credentials return `401`. An untrusted proxy or disallowed identity returns `403`.

## Read endpoints

| Request | Authentication | Successful response |
| --- | --- | --- |
| `GET /health` | None | Plain text `ok`. An unhealthy service returns `503` and `unhealthy`. |
| `GET /metrics` | Controlled by `web.metrics_auth` | Prometheus text. Disabled metrics return `404` after authentication. |
| `GET /` | Required | Dashboard HTML. |
| `GET /data` | Required | JSON with camera counts, categories, GPU, model, mode, revision, editable policy and job lists. |

```bash
base=http://127.0.0.1:8765
curl -fsS "$base/health"
curl -fsS -u admin "$base/metrics" | grep '^cammod_'
curl -fsS -u admin "$base/" -o /dev/null
curl -fsS -u admin "$base/data" | jq '{mode,model,revision,cameras}'
```

The `jq` examples need the jq command. The unfiltered response includes private paths and scores. It returns up to 100 queued or running jobs, 200 flagged entries, 60 recent jobs, 50 errors and the quarantine inventory.

## Job controls

All writes require `Content-Type: application/json` and `X-Cammod: 1`. Missing headers return `403`. The application limits request bodies to 65,536 bytes. A successful write returns `{"ok":true}`.

- `POST /job/{id}/hold` sets a hold and clears expiry. It cannot recover a deleted recording.
- `POST /job/{id}/restore` moves a quarantined file to the original path and holds it. This changes the filesystem even when automatic processing is in dry-run.

Use the exact `id` from `storage` in `/data`. The following shell function accepts the operation as its first argument and the ID as its second. Run each example only on a disposable quarantine entry you intend to change.

```bash
job_action() {
  curl -fsS -u admin -H 'X-Cammod: 1' -H 'Content-Type: application/json' \
    -d '{}' "$base/job/$2/$1"
}
read -r -p 'Fixture job ID: ' id
job_action hold "$id"
job_action restore "$id"
```

Unknown operations return `404`. Missing jobs, invalid state and restore collisions return `409`. Check the destination before retrying. There is no HTTP delete operation.

## Settings

`POST /settings` accepts a current `revision`, the desired `mode` and a complete `policy` object with exactly `words`, `allow`, `thresholds` and `actions`. Use the following example on a fixture deployment to set dry-run while retaining editable rules.

```bash
set -o pipefail
curl -fsS -u admin "$base/data" | jq '{revision,mode:"dry-run",policy}' |
  curl -fsS -u admin -H 'X-Cammod: 1' -H 'Content-Type: application/json' \
    --data-binary @- "$base/settings"
```

A stale revision or a changed configuration file returns `409`. Reload the dashboard before editing. Invalid settings return `400`. The endpoint cannot grant `allow_delete` or change camera overrides. Saving rewrites the YAML and removes comments.
