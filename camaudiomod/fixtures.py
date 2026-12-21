import json
import subprocess
import sys
from pathlib import Path

import yaml

dest = Path(sys.argv[1])
for line in (dest / "labels.jsonl").read_text().splitlines():
    path = dest / json.loads(line)["path"]
    volume = "0.05" if path.stem == "5" else "1"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-f",
            "lavfi",
            "-i",
            "color=size=320x180:rate=5:duration=6",
            "-i",
            str(path.with_suffix(".wav")),
            "-af",
            f"adelay=500:all=1,volume={volume},apad",
            "-t",
            "6",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            "-c:v",
            "ffv1",
            str(path),
        ],
        check=True,
    )
c = yaml.safe_load(Path("example.yaml").read_text())
c["policy"]["detox"] = False
c["asr"].update(gpu_required=False, port=18181, model="base.en")
(dest / "cpu.yaml").write_text(yaml.safe_dump(c))
