# Deployment

## Coordinating writes

Keep a separate verified backup. Confirm real-world errors and throughput in dry-run first. Rehearse the following on an isolated fixture tree with the same filesystem and user IDs. The repository installer does not perform these steps.

1. Check installed organizer and cleanup ExecStart paths against deploy/organizer.conf and deploy/cleanup.conf. The service drop-ins use flock exclusively around the existing commands. The moderator takes a shared nonblocking lock for file actions. Adjust any alternate cron scripts to take the same exclusive lock. Existing recording continues without a shared lock. All participants must use the same lock inode on the same kernel. A separate host with an independent /run is insufficient.
2. Place the private directory outside retention, with mode 0700, owned by cammod. Verify a common mount. A rename across separate bind mounts can fail even if device numbers match. Preserve the common parent as one writable mount in the service. Restrict writes through ACLs. Do not grant write permission to the complete media library.
3. Check all shell paths before applying ACLs. Grant directory create and rename access, plus file read access. No permission to change the media bytes is required. Retain CAP_LEASE. Recorder files may be owned by another UID.
4. Update YAML while stopped. Begin with mode quarantine, expiry_days 0 and allow_delete false. Keep active hold copies outside the retention tree. Only a rule with a quarantine or delete action moves an eligible clip. A flag stays in place. Dashboard restore uses the original path. Recreate an absent parent privately with its previous permissions before restoring. A restored clip is held in the app but keeps its original mtime, so external cleanup may immediately remove it.

```sh
sudo systemctl stop camera-moderator
sudo install -d -m 700 -o cammod -g cammod /media/camera-quarantine
findmnt -T /media/camera-quarantine
findmnt -T /media/recordings
for pair in organizer cleanup; do
 unit="camera-recording-$pair.service"
 sudo install -D -m644 "deploy/$pair.conf" "/etc/systemd/system/$unit.d/cammod.conf"
done
for cam in living upstairs basement garage; do
 sudo find "/media/recordings/$cam" -type d -exec setfacl -m u:cammod:rwx,d:u:cammod:rwx {} +
done
sudo systemctl edit camera-moderator
```

Use this drop-in if /media is a dedicated common mount for these directories. A narrower common parent is preferable. Systemd can add mount boundaries at ReadWritePaths entries. Confirm a complete quarantine and restore under the service account using expendable fixtures before proceeding.

```ini
[Service]
ReadWritePaths=/media
```

```sh
sudoedit /etc/camera-moderator/config.yaml
sudo systemctl daemon-reload
sudo systemctl restart camera-whisper camera-moderator
```

For direct removal, separately set allow_delete true, mode delete and a specific category action delete. Set daily_limit conservatively. For timed purge, explicitly set allow_delete true and a positive expiry_days. Timed purge covers quarantines, including those selected by moderation models. Keep it disabled if all deletions must require an exact phrase. Review remains possible until expiry. A hold cancels expiry. To freeze operations immediately stop camera-moderator. Set dry-run, expiry_days 0 and allow_delete false before restarting. Prior dry-run results do not automatically replay when mode changes.

## Monitoring and proxy

- GET /health returns 200 for a recent scan, responding Whisper server, live workers, available requested GPU and no recent terminal failures. It is unauthenticated. Set Uptime Kuma to HTTP on that path. This check does not run model inference. Monitor failed jobs, per-camera ingest gaps and queue growth independently. GPU metrics are whole-device samples. Prometheus gauges reflect the retained metadata window. Quarantined measures current inventory. Pending age measures time since admission. Unadmitted counts eligible files waiting outside the bounded queue. See deploy/prometheus.yml and import deploy/grafana.json using your default Prometheus datasource.
- Basic auth uses CAMMOD_PASSWORD from /etc/camera-moderator.env. Protect it with TLS or an SSH tunnel. Bind the web listener to a specific private address for remote scraping and firewall it. Healthchecks only pings on a healthy scan. Forward the systemd journal for camera-moderator.service to Loki. Parse the MESSAGE field as JSON. Inference request bodies must never be logged.
- For Traefik, use a dedicated HTTPS hostname with no subpath. Point the service at the configured bind address and port. Set web.auth to oidc, trusted_proxy to Traefik's **direct source IP**, and users to the exact approved identifiers. Restrict network access to Traefik only. On localhost, any process can forge a forwarded header, so use a dedicated trusted network for shared hosts. Clear X-Forwarded-User before the OIDC forward-auth middleware, then copy it only from a verified identity provider response. No client-supplied identity or X-Forwarded-For is trusted. Example dynamic configuration follows. Substitute your actual middleware address and hostname.

```yaml
http:
  routers:
    camera:
      rule: Host(`camera.example.internal`)
      tls: {}
      middlewares: [strip-user, verify-user]
      service: camera
  middlewares:
    strip-user:
      headers:
        customRequestHeaders:
          X-Forwarded-User: ""
    verify-user:
      forwardAuth:
        address: http://oidc-proxy:4180/verify
        trustForwardHeader: false
        authResponseHeaders: [X-Forwarded-User]
  services:
    camera:
      loadBalancer:
        servers:
          - url: http://10.0.0.50:8765
```

Basic scrape credentials don't work with OIDC mode. Use an authenticated proxy scrape route or disable metrics_auth only on an isolated network with /metrics restricted by firewall or proxy. Avoid an interactive login redirect on the Kuma path.

## Optional Docker

The provided Linux Docker Compose deployment runs the web and job service alongside the native camera-whisper unit. It uses host networking for loopback inference and the NVIDIA container runtime for nvidia-smi. Use a recent Docker Compose with gpus support. Run native installation once for the user, cache, lock and CUDA backend. Keep the native moderator stopped. Set the same timezone as the recorder. The example is deliberately read-only for recordings.

```sh
sudo systemctl disable --now camera-moderator
sudo systemctl enable --now camera-whisper
sudo env CAMMOD_UID="$(id -u cammod)" CAMMOD_GID="$(id -g cammod)" docker compose up --build -d
```

Keep Docker in dry-run until UID mappings, lease capabilities and a common writable recording/quarantine mount have been verified in a disposable deployment. Docker and native services must never share an active database concurrently.

## Backup and recovery

Stop the service and snapshot /var/lib/camera-moderator including WAL files, /etc/camera-moderator, /etc/camera-moderator.env, unit drop-ins and the private quarantine together. Keep backups encrypted. Restore a matching set while stopped. Verify owners, mount points and permissions. Start in dry-run. Running jobs requeue. Interrupted moves or deletes become held review entries or held quarantine entries. Inspect orphaned files by identifier and verify stored SHA-256 before manual recovery. Never infer a successful deletion from a missing path. Lost or stale databases can permit replay. Restore data independently from backup if an irreversible action was wrong.

For removal, restore wanted quarantines first, stop and disable both units, or run docker compose down with the same UID/GID environment. Remove only the installed camera-moderator.service and camera-whisper.service, their specific overrides, the two cammod.conf organizer/cleanup drop-ins and /etc/tmpfiles.d/camera-moderator.conf. Run systemctl daemon-reload. Revoke cammod ACL entries including inherited defaults, preserving other ACL changes. Archive state, secrets and quarantine before retiring the cammod account and /opt/camera-moderator. Preserve the recorder scripts, storage, GPU drivers and any shared Ollama models.
