import argparse
import hmac
import json
import logging
import os
import signal
import threading
import time
from collections import Counter
from pathlib import Path

import requests
import yaml
from flask import Flask, Response, abort, render_template, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Gauge,
    generate_latest,
)
from waitress import serve

from camaudiomod.config import Config, read
from camaudiomod.engine import Engine, sync_dir
from camaudiomod.pipeline import gpu


def stats(e):
    with e.mu:
        rows = e.rows(
            """SELECT cam,sum(status IN ('done','quarantined')) processed,sum(action IN ('flag','would-delete','would-quarantine','quarantined','deleted','restored')) flagged,
  sum(status='quarantined') quarantined,sum(action='deleted') deleted,sum(status='failed') failures,
  sum(status='pending') queued,coalesce(max(case when status='pending' then ?-queued end),0) oldest_seconds,
  coalesce(avg(CASE WHEN status IN ('done','quarantined') THEN elapsed END),0) latency_seconds,sum(status='running') running FROM jobs GROUP BY cam""",
            time.time(),
        )
        bycam = {r.pop("cam"): r for r in rows}
        for cam, n in e.backlog.items():
            bycam.setdefault(cam, {})["unadmitted"] = n
        categories = Counter()
        for row in e.rows(
            "SELECT cam,cats,count(*) n FROM jobs WHERE cats!='[]' GROUP BY cam,cats"
        ):
            for k in json.loads(row["cats"]):
                categories[row["cam"], k] += row["n"]
    return bycam, categories


def usage(c):
    try:
        return dict(zip(["utilization_percent", "used_mb", "free_mb"], gpu(c.asr), strict=True))
    except Exception:
        return {}


def ready(port):
    try:
        with requests.Session() as session:
            session.trust_env = False
            return session.get(
                f"http://127.0.0.1:{port}/health", timeout=2, allow_redirects=False
            ).json() == {"status": "ok"}
    except Exception:
        return False


def health(e):
    now = time.time()
    with e.mu:
        return (
            ready(e.c.asr.port)
            and now - e.last_scan < max(120, e.c.scan_seconds * 3)
            and all(now - t < 600 for t in e.running.values())
            and all(t.is_alive() for t in getattr(e, "threads", []))
            and not e.rows(
                "SELECT 1 FROM jobs WHERE status='failed' AND finished>? LIMIT 1",
                now - 600,
            )
            and (not e.c.asr.gpu_required or bool(usage(e.c)))
        )


def metrics(e):
    reg = CollectorRegistry()
    cams, cats = stats(e)
    keys = "processed flagged quarantined deleted failures queued unadmitted oldest_seconds latency_seconds running".split()
    for name in keys:
        g = Gauge(
            "cammod_" + name,
            "Current metadata window per camera",
            ["camera"],
            registry=reg,
        )
        for cam in e.c.cameras:
            g.labels(cam).set(cams.get(cam, {}).get(name, 0))
    g = Gauge(
        "cammod_category",
        "Recordings by category",
        ["camera", "category"],
        registry=reg,
    )
    for pair, n in cats.items():
        g.labels(*pair).set(n)
    for k, v in usage(e.c).items():
        Gauge("cammod_gpu_" + k, k, registry=reg).set(v)
    return Response(generate_latest(reg), content_type=CONTENT_TYPE_LATEST)


def web(e, path):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 65536
    w = e.c.web
    password = os.getenv("CAMMOD_PASSWORD", "")
    if w.auth == "basic" and len(password) < 16:
        raise ValueError("CAMMOD_PASSWORD too short")

    @app.before_request
    def auth():
        if request.path == "/health" or (request.path == "/metrics" and not w.metrics_auth):
            return
        if w.auth == "oidc":
            if (
                request.remote_addr != w.trusted_proxy
                or request.headers.get("X-Forwarded-User") not in w.users
            ):
                abort(403)
        else:
            a = request.authorization
            if (
                not a
                or a.type != "basic"
                or a.username not in w.users
                or not hmac.compare_digest((a.password or "").encode(), password.encode())
            ):
                return Response(
                    status=401,
                    headers={"WWW-Authenticate": 'Basic realm="Camera moderation"'},
                )
        if request.method == "POST" and (
            request.headers.get("X-Cammod") != "1" or not request.is_json
        ):
            abort(403)

    @app.after_request
    def secure(res):
        res.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            }
        )
        return res

    @app.get("/health")
    def status():
        return ("ok", 200) if health(e) else ("unhealthy", 503)

    @app.get("/metrics")
    def scrape():
        if not w.metrics:
            abort(404)
        return metrics(e)

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/data")
    def data():
        cams, cats = stats(e)
        c = e.c
        return dict(
            cameras={k: cams.get(k, {}) for k in c.cameras},
            categories=dict(sum((Counter({k: n}) for (_, k), n in cats.items()), Counter())),
            gpu=usage(c),
            model=c.asr.model,
            mode=c.mode,
            revision=c.revision(),
            policy=c.policy.model_dump(include={"words", "thresholds", "allow", "actions"}),
            jobs=e.rows(
                "SELECT * FROM jobs WHERE status IN ('pending','running') ORDER BY stamp LIMIT 100"
            ),
            flags=e.rows(
                "SELECT * FROM jobs WHERE action NOT IN ('','keep') ORDER BY finished DESC LIMIT 200"
            ),
            storage=e.rows(
                "SELECT * FROM jobs WHERE status='quarantined' ORDER BY finished DESC"
            ),
            logs=e.rows("SELECT * FROM jobs ORDER BY coalesce(finished,queued) DESC LIMIT 60"),
            errors=e.rows(
                "SELECT * FROM jobs WHERE error IS NOT NULL ORDER BY finished DESC LIMIT 50"
            ),
        )

    @app.post("/job/<key>/<kind>")
    def change(key, kind):
        with e.mu:
            try:
                if kind == "restore":
                    e.change(key, kind)
                elif kind == "hold":
                    if e.get(key)["action"] == "deleted":
                        abort(409)
                    e.update(key, held=1, expiry=None)
                else:
                    abort(404)
            except (IndexError, OSError, ValueError):
                abort(409)
        return {"ok": True}

    @app.post("/settings")
    def settings():
        body = request.get_json()
        with e.mu:
            if body.get("revision") != e.c.revision() or read(path) != e.c:
                abort(409)
            if set(body.get("policy", {})) != {
                "words",
                "thresholds",
                "allow",
                "actions",
            }:
                abort(400)
            d = e.c.model_dump()
            d["mode"] = body.get("mode")
            d["policy"].update(body["policy"])
            try:
                new = Config.model_validate(d)
            except ValueError:
                abort(400)
            tmp = path.with_suffix(f".{time.time_ns()}.new")
            with tmp.open("x") as out:
                yaml.safe_dump(d, out, sort_keys=False)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, path)
            e.c = new
            sync_dir(path.parent)
            logging.info("settings changed %s", new.revision())
        return {"ok": True}

    return app


def monitor(e):
    next_ping = 0
    while not e.stop.is_set():
        try:
            e.scan()
            e.expire()
            url = os.getenv("HEALTHCHECK_URL")
            if url and time.time() >= next_ping and health(e):
                requests.get(url, timeout=5, allow_redirects=False).raise_for_status()
                next_ping = time.time() + e.c.heartbeat_seconds
        except Exception as exc:
            logging.error("scan or heartbeat %s", type(exc).__name__)
        e.stop.wait(e.c.scan_seconds)


class JsonLog(logging.Formatter):
    def format(self, r):
        return json.dumps(
            dict(time=self.formatTime(r), level=r.levelname, message=r.getMessage())
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    c = read(args.config)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLog())
    logging.basicConfig(level=c.log_level, handlers=[handler])
    e = Engine(c)
    if args.retry_failed:
        e.db.execute(
            "UPDATE jobs SET status='pending',attempts=0,retry=0 WHERE status='failed'"
        )
        return
    app = web(e, args.config)
    e.threads = [threading.Thread(target=e.worker, daemon=True) for _ in range(c.workers)]
    for thread in e.threads:
        thread.start()
    threading.Thread(target=monitor, args=(e,), daemon=True).start()

    def stop(*_):
        raise SystemExit

    signal.signal(signal.SIGTERM, stop)
    try:
        serve(app, host=c.web.bind, port=c.web.port, max_request_body_size=65536)
    finally:
        e.stop.set()
        for t in e.threads:
            t.join(30)


if __name__ == "__main__":
    main()
