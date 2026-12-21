"""Start a private whisper.cpp process and verify actual backend selection."""

import os
import socket
import subprocess
import threading
import time


def start(binary, weights, a):
    args = [
        str(binary),
        "--host",
        "127.0.0.1",
        "--port",
        str(a.port),
        "-t",
        str(a.threads),
        "-m",
        str(weights),
        "-nc",
        "-nfa" if a.gpu_required else "-ng",
    ]
    with socket.socket() as check:
        if os.name == "posix":
            check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        check.bind(("127.0.0.1", a.port))
    process = subprocess.Popen(
        args,
        env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(a.gpu)),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    found = threading.Event()

    def discard():
        # Discard client content and decoder output, including failed requests.
        for line in process.stderr:
            if b"whisper_backend_init_gpu: using CUDA" in line:
                found.set()
            if b"whisper_backend_init_gpu: failed" in line:
                found.clear()

    threading.Thread(target=discard, daemon=True).start()
    try:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("Whisper exited during startup")
            try:
                with socket.create_connection(("127.0.0.1", a.port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.2)
        else:
            raise TimeoutError("Whisper startup")
        if a.gpu_required and not found.wait(1):
            raise RuntimeError("Whisper did not select CUDA")
        return process
    except BaseException:
        process.terminate()
        process.wait()
        raise
