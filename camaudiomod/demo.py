"""Disposable dry-run UI using the synthetic WAV/MKV fixtures only."""

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import yaml

from camaudiomod.app import main

source = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    d = yaml.safe_load(Path("example.yaml").read_text())
    d.update(
        state=str(root / "state"),
        quarantine=str(root / "private"),
        lock=str(root / "lock"),
        settle_seconds=1,
        scan_seconds=5,
    )
    d["web"]["port"] = 18765
    d["asr"].update(port=18181, model="base.en", gpu_required=False)
    d["policy"]["detox"] = False
    for cam, settings in d["cameras"].items():
        target = root / cam
        target.mkdir()
        settings["root"] = str(target)
        for n in range(1, 7):
            path = target / f"{cam}-{n}.mkv"
            shutil.copyfile(source / f"{n}.mkv", path)
            os.utime(path, (time.time() - 100 - n * 60,) * 2)
    config = root / "config.yaml"
    config.write_text(yaml.safe_dump(d))
    sys.argv = ["app.py", str(config)]
    main()
