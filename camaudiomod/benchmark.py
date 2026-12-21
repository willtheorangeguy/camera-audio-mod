"""Read-only serial evaluation. Never imports the job runner or applies file actions."""

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import jiwer
import psutil

from camaudiomod.config import read
from camaudiomod.pipeline import Local, analyze, gpu


def normalize(s):
    return " ".join(re.findall(r"\w+", s.casefold()))


def bench(args, c, name):
    a = c.asr
    a.model = name
    a.gpu_required = not args.cpu
    weights = args.models / f"ggml-{name}.bin"
    from camaudiomod.server import start as start_server

    a.port = args.port
    args.port += 1
    baseline = None if args.cpu else gpu(a)[1]
    server = start_server(args.server, weights, a)
    stop = threading.Event()
    peak = [0, None]

    def sample():
        while not stop.wait(0.2):
            try:
                peak[0] = max(
                    peak[0],
                    sum(
                        psutil.Process(pid).memory_info().rss
                        for pid in [os.getpid(), server.pid]
                    ),
                )
                if not args.cpu:
                    peak[1] = max(peak[1] or 0, gpu(a)[1])
            except (psutil.Error, OSError):
                return

    t = threading.Thread(target=sample, daemon=True)
    t.start()
    try:
        model = Local(a)
        rows = [
            json.loads(line) for line in args.labels.read_text().splitlines() if line.strip()
        ]
        if not rows:
            raise ValueError("empty labels")
        if not args.cold:
            warm = next((row for row in rows if row["text"]), rows[0])
            analyze(args.labels.parent / warm["path"], c, warm["camera"], model)
        times = []
        duration = 0
        counts = dict(tp=0, fp=0, tn=0, fn=0)
        refs, hyps = [], []
        for row in rows:
            if type(row["flag"]) is not bool:
                raise ValueError("boolean flag required")
            start = time.monotonic()
            path = args.labels.parent / row["path"]
            import hashlib

            with path.open("rb") as f:
                hashlib.file_digest(f, "sha256")
            try:
                r = analyze(path, c, row["camera"], model)
            except Exception as exc:
                if args.details:
                    print("failed", len(times) + 1, type(exc).__name__, file=sys.stderr)
                raise
            if args.details:
                print(
                    name,
                    len(times) + 1,
                    r.action,
                    r.reason,
                    sorted(r.categories),
                    file=sys.stderr,
                    flush=True,
                )
            times.append(time.monotonic() - start)
            duration += r.duration
            refs.append(normalize(row["text"]))
            hyps.append(normalize(r.text))
            flagged = r.action != "keep"
            counts[("t" if flagged == row["flag"] else "f") + ("p" if flagged else "n")] += 1
        return dict(
            model=name,
            device="cpu" if args.cpu else "cuda",
            n=len(rows),
            seconds=round(sum(times), 3),
            audio_seconds=duration,
            mean=round(sum(times) / len(rows), 3),
            speed=round(duration / sum(times), 3),
            wer=jiwer.wer(refs, hyps),
            rss_mib=peak[0] // 1048576,
            gpu_total_used_mib=peak[1],
            gpu_baseline_mib=baseline,
            p95_seconds=round(sorted(times)[max(0, (len(times) * 95 + 99) // 100 - 1)], 3),
            **counts,
        )
    finally:
        stop.set()
        server.terminate()
        try:
            server.wait(5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
        t.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("labels", type=Path)
    parser.add_argument("server", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("--cold", action="store_true")
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--port", type=int, default=18182)
    parser.add_argument(
        "--names", nargs="+", default=["base.en", "small.en", "small", "large-v3-turbo"]
    )
    args = parser.parse_args()
    for name in args.names:
        print(json.dumps(bench(args, read(args.config), name)), flush=True)
