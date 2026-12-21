import ctypes
import fcntl
import fnmatch
import hashlib
import json
import logging
import os
import signal
import sqlite3
import stat
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from camaudiomod.pipeline import Local, analyze, edges

DAY = 86400


def identity(s):
    return f"{s.st_dev}-{s.st_ino}-{s.st_size}-{s.st_mtime_ns}"


def check(path, key):
    s = path.lstat()
    if (
        path.resolve() != path
        or not stat.S_ISREG(s.st_mode)
        or s.st_nlink != 1
        or identity(s) != key
    ):
        raise ValueError("changed file")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def move(src, dst):
    # RENAME_NOREPLACE prevents a restore from overwriting a new clip.
    if ctypes.CDLL(None, use_errno=True).renameat2(
        -100, os.fsencode(src), -100, os.fsencode(dst), 1
    ):
        raise OSError(ctypes.get_errno(), "rename")
    sync_dir(src.parent)
    sync_dir(dst.parent)


def protected(c, path):
    return path.with_suffix(".hold").exists() or any(
        fnmatch.fnmatch(str(path), g) for g in c.protected
    )


@contextmanager
def lease(path, key, sha):
    check(path, key)
    with path.open("rb") as f:
        fd = f.fileno()
        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_RDLCK)
        if hashlib.file_digest(f, "sha256").hexdigest() != sha:
            raise ValueError("digest")
        check(path, key)
        if fcntl.fcntl(fd, fcntl.F_GETLEASE) != fcntl.F_RDLCK:
            raise ValueError("writer")
        yield fd


def timestamp(path, s):
    try:
        return datetime.strptime(path.stem[-19:], "%Y-%m-%d_%H-%M-%S").timestamp()
    except ValueError:
        return s.st_mtime


class Engine:
    def __init__(self, c, model=None):
        self.c = c
        self.model = model or Local(c.asr)
        self.mu = threading.RLock()
        self.backlog = {}
        self.last_prune = 0
        self.last_scan = 0
        self.running = {}
        self.stop = threading.Event()
        state = Path(c.state)
        state.mkdir(mode=0o700, exist_ok=True)
        self.guard = (state / "instance").open("a")
        fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        signal.signal(signal.SIGIO, signal.SIG_IGN)
        self.db = sqlite3.connect(
            state / "jobs.db", check_same_thread=False, isolation_level=None
        )
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
  PRAGMA journal_mode=WAL;
  PRAGMA synchronous=FULL;
  CREATE TABLE IF NOT EXISTS jobs(
   id TEXT PRIMARY KEY,cam TEXT,path TEXT,stamp REAL,queued REAL,status TEXT,revision TEXT,model TEXT,
   cats TEXT DEFAULT '[]',scores TEXT,action TEXT DEFAULT '',reason TEXT,elapsed REAL,error TEXT,
   expiry REAL,held INTEGER DEFAULT 0,sha TEXT,finished REAL,deleted REAL,attempts INTEGER DEFAULT 0,
   timings TEXT,ends REAL,heads TEXT,tails TEXT,retry REAL DEFAULT 0);
  CREATE INDEX IF NOT EXISTS neighbors ON jobs(cam,stamp);
  CREATE INDEX IF NOT EXISTS endings ON jobs(cam,ends);
  CREATE INDEX IF NOT EXISTS queue ON jobs(status,stamp);
  UPDATE jobs SET status='pending' WHERE status='running';
  """)
        self.recover()

    def rows(self, sql, *args):
        with self.mu:
            return [dict(r) for r in self.db.execute(sql, args)]

    def update(self, key, **fields):
        with self.mu:
            self.db.execute(
                "UPDATE jobs SET " + ",".join(k + "=?" for k in fields) + " WHERE id=?",
                (*fields.values(), key),
            )

    def get(self, key):
        return self.rows("SELECT * FROM jobs WHERE id=?", key)[0]

    def target(self, key):
        return Path(self.c.quarantine) / (key + ".mkv")

    def recover(self):
        for j in self.rows(
            "SELECT * FROM jobs WHERE status IN ('moving','restoring','deleting')"
        ):
            key = j["id"]
            q = self.target(key)
            src = Path(j["path"])
            status = "review"
            try:
                if q.exists():
                    check(q, key)
                    status = "quarantined"
                elif src.exists():
                    check(src, key)
            except Exception:
                status = "review"
            self.update(
                key,
                status=status,
                held=1,
                action="flag",
                error="interrupted " + j["status"],
                finished=time.time(),
            )

    @contextmanager
    def maintenance(self):
        with open(self.c.lock, "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            yield

    def scan(self):
        c = self.c
        now = time.time()
        candidates = []
        for cam, camera in c.cameras.items():
            root = Path(camera.root)
            if not root.is_dir() or root.resolve() != root:
                raise FileNotFoundError(cam)
            for path in root.rglob("*.mkv"):
                try:
                    s = path.lstat()
                except FileNotFoundError:
                    continue
                if (
                    not stat.S_ISREG(s.st_mode)
                    or not c.settle_seconds <= now - s.st_mtime <= 3600 * c.lookback_hours
                ):
                    continue
                candidates.append((timestamp(path, s), cam, str(path), identity(s)))
        with self.mu:
            if now - self.last_prune > 3600:
                self.db.execute(
                    "DELETE FROM jobs WHERE finished<? AND status IN ('done','failed') AND held=0",
                    (now - c.metadata_days * DAY,),
                )
                self.last_prune = now
            known = {
                j["id"]: j
                for j in self.rows(
                    "SELECT id,path,status,cam FROM jobs WHERE queued>=? OR status NOT IN ('done','failed')",
                    now - c.lookback_hours * 3600 - DAY,
                )
            }
            room = c.queue_limit - sum(
                j["status"] in ("pending", "running") for j in known.values()
            )
            self.backlog = {}
            for stamp, cam, path, key in sorted(candidates):
                if key in known:
                    j = known[key]
                    if (
                        j["path"] != path
                        and j["cam"] == cam
                        and j["status"] in ("done", "pending", "failed")
                    ):
                        self.update(key, path=path)
                elif room > 0:
                    self.db.execute(
                        "INSERT OR IGNORE INTO jobs(id,cam,path,stamp,queued,status) VALUES(?,?,?,?,?,'pending')",
                        (key, cam, path, stamp, now),
                    )
                    room -= 1
                else:
                    self.backlog[cam] = self.backlog.get(cam, 0) + 1
            self.last_scan = time.time()

    def claim(self):
        with self.mu:
            rows = self.rows(
                """SELECT * FROM jobs WHERE status='pending' AND retry<=?
    AND cam NOT IN (SELECT cam FROM jobs WHERE status='running') ORDER BY stamp LIMIT 1""",
                time.time(),
            )
            if not rows:
                return
            j = rows[0]
            self.update(j["id"], status="running", attempts=j["attempts"] + 1)
            self.running[j["id"]] = time.time()
            return j, self.c

    def work(self):
        job = self.claim()
        if not job:
            return False
        j, c = job
        key, cam, path = j["id"], j["cam"], Path(j["path"])
        start = time.monotonic()
        try:
            check(path, key)
            # Even dry-run should defer active segments. A read-only observer
            # without CAP_LEASE can still report using age and probe checks.
            with path.open("rb") as source:
                try:
                    fcntl.fcntl(source.fileno(), fcntl.F_SETLEASE, fcntl.F_RDLCK)
                except PermissionError:
                    if c.mode != "dry-run":
                        raise
            sha = digest(path)
            r = analyze(path, c, cam, self.model)
            check(path, key)
            with self.mu:
                if c != self.c:
                    raise ValueError("policy changed")
                heads, tails = edges(r, c.rules(cam))
                end = j["stamp"] + r.duration
                neighbors = self.rows(
                    """SELECT * FROM jobs WHERE cam=? AND revision=? AND id<>?
      AND (ends BETWEEN ? AND ? OR stamp BETWEEN ? AND ?)""",
                    cam,
                    c.revision(),
                    key,
                    j["stamp"] - 3,
                    j["stamp"] + 3,
                    end - 3,
                    end + 3,
                )
                for old in neighbors:
                    links = set()
                    if old["stamp"] < j["stamp"] and abs(old["ends"] - j["stamp"]) <= 3:
                        links.update(
                            heads[k] for k in heads.keys() & json.loads(old["tails"]).keys()
                        )
                    if old["stamp"] > j["stamp"] and abs(old["stamp"] - end) <= 3:
                        links.update(
                            tails[k] for k in tails.keys() & json.loads(old["heads"]).keys()
                        )
                    if links:
                        self.update(
                            old["id"],
                            cats=json.dumps(sorted(set(json.loads(old["cats"])) | links)),
                            held=1,
                            expiry=None,
                            action="flag",
                            reason="boundary",
                        )
                        r.categories.update(links)
                        r.review("boundary")
                if (heads or tails) and r.action in ("delete", "quarantine"):
                    r.review("possible boundary")
                self.update(key, ends=end, heads=json.dumps(heads), tails=json.dumps(tails))
                if protected(c, path) or self.get(key)["held"]:
                    r.review("protected")
                self.update(
                    key,
                    sha=sha,
                    revision=c.revision(),
                    model=json.dumps(
                        {
                            "whisper.cpp-1.8.2": c.asr.model,
                            "silero": "6.2.0",
                            "policy": c.rules(cam).version,
                            "detoxify": "unbiased-c7548aa0" if c.rules(cam).detox else None,
                            "ollama": c.rules(cam).llm
                            if c.rules(cam).context != "off"
                            else None,
                        }
                    ),
                    reason=r.reason,
                    cats=json.dumps(sorted(r.categories)),
                    scores=json.dumps(r.scores),
                    timings=json.dumps(
                        [[s.start, s.end, s.avg_logprob, s.no_speech_prob] for s in r.segments]
                    ),
                    error=None,
                )
                if r.action in ("quarantine", "delete") and c.mode != "dry-run":
                    self.change(
                        key,
                        "delete"
                        if c.mode == "delete" and r.action == "delete"
                        else "quarantine",
                    )
                else:
                    action = (
                        "would-" + r.action
                        if r.action in ("delete", "quarantine")
                        else r.action
                    )
                    self.update(key, status="done", action=action, finished=time.time())
                self.update(key, elapsed=time.monotonic() - start)
                logging.info("processed %s %s %s", cam, key, self.get(key)["action"])
        except Exception as exc:
            with self.mu:
                status = self.get(key)["status"]
                if status == "running":
                    self.update(
                        key,
                        status="pending" if j["attempts"] < 2 else "failed",
                        retry=time.time() + 60,
                        error=type(exc).__name__,
                        elapsed=time.monotonic() - start,
                        finished=time.time(),
                    )
                elif status in ("moving", "deleting"):
                    self.recover()
                logging.error("processing %s %s %s", cam, key, type(exc).__name__)
        finally:
            with self.mu:
                self.running.pop(key, None)
        return True

    def change(self, key, kind):
        with self.mu, self.maintenance():
            c = self.c
            j = self.get(key)
            path = Path(j["path"])
            q = self.target(key)
            now = time.time()
            if (
                q.parent.resolve() != q.parent
                or q.parent.stat().st_mode & 0o077
                or q.parent.stat().st_uid != os.geteuid()
            ):
                raise PermissionError("private quarantine required")
            if (
                not path.is_relative_to(c.cameras[j["cam"]].root)
                or path.parent.resolve() != path.parent
            ):
                raise ValueError("path")
            if kind == "restore":
                if j["status"] != "quarantined":
                    raise ValueError("status")
                with lease(q, key, j["sha"]):
                    self.update(key, status="restoring")
                    try:
                        move(q, path)
                    except Exception:
                        self.recover()
                        raise
                    self.update(
                        key,
                        status="done",
                        held=1,
                        expiry=None,
                        action="restored",
                        finished=now,
                    )
                return
            expire = kind == "expire"
            if (
                c.mode == "dry-run"
                or j["held"]
                or protected(c, path)
                or j["revision"] != c.revision()
            ):
                raise PermissionError("protected")
            if expire:
                if (
                    not c.expiry_days
                    or j["status"] != "quarantined"
                    or not j["expiry"]
                    or j["expiry"] > now
                ):
                    raise ValueError("expiry")
            elif j["status"] != "running" or kind not in ("delete", "quarantine"):
                raise ValueError("status")
            delete = kind != "quarantine"
            if delete:
                if not c.allow_delete or (not expire and c.mode != "delete"):
                    raise PermissionError("delete disabled")
                if (
                    self.rows("SELECT count(*) n FROM jobs WHERE deleted>?", now - DAY)[0]["n"]
                    >= c.daily_limit
                ):
                    if not expire:
                        self.update(
                            key,
                            status="done",
                            action="flag",
                            reason="limit",
                            finished=now,
                        )
                    return
            with lease(q if expire else path, key, j["sha"]) as fd:
                if not expire:
                    self.update(key, status="moving")
                    move(path, q)
                check(q, key)
                if delete:
                    self.update(key, status="deleting", deleted=now)
                    if protected(c, path) or fcntl.fcntl(fd, fcntl.F_GETLEASE) != fcntl.F_RDLCK:
                        raise PermissionError("changed")
                    q.unlink()
                    sync_dir(q.parent)
                    self.update(key, status="done", action="deleted", finished=now, expiry=None)
                else:
                    self.update(
                        key,
                        status="quarantined",
                        action="quarantined",
                        finished=now,
                        expiry=now + c.expiry_days * DAY if c.expiry_days else None,
                    )

    def expire(self):
        with self.mu:
            if self.c.mode == "dry-run":
                return
            for j in self.rows(
                "SELECT id FROM jobs WHERE status='quarantined' AND held=0 AND expiry<=?",
                time.time(),
            ):
                try:
                    self.change(j["id"], "expire")
                except Exception as e:
                    self.recover()
                    self.update(j["id"], held=1, error=type(e).__name__)

    def worker(self):
        while not self.stop.is_set():
            if not self.work():
                self.stop.wait(1)
