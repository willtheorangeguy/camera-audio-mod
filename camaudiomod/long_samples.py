"""Build minute-long synthetic recordings from the six output files of fixtures.py."""

import json
import subprocess
import sys
from pathlib import Path

dest = Path(sys.argv[1]).resolve()
rows = [json.loads(line) for line in (dest / "labels.jsonl").read_text().splitlines()]
with (dest / "minute.jsonl").open("x") as manifest:
    for i, indices in enumerate(
        [
            [1, 2, 5, 1, 5, 2, 5, 1, 2, 5],
            [1, 5, 1, 3, 1, 4, 5, 2, 6, 1],
            [1, 1, 1, 5, 5, 2, 2, 1, 1, 1],
            [1, 2, 3, 5, 4, 5, 6, 1, 4, 1],
        ]
    ):
        name = f"minute-{i}.mkv"
        playlist = dest / f"minute-{i}.txt"
        playlist.write_text("".join(f"file '{n}.mkv'\n" for n in indices))
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-f",
                "concat",
                "-i",
                str(playlist),
                "-c",
                "copy",
                str(dest / name),
            ],
            check=True,
        )
        label = dict(
            camera="living",
            path=name,
            text=" ".join(rows[n - 1]["text"] for n in indices),
            flag=any(rows[n - 1]["flag"] for n in indices),
        )
        print(json.dumps(label), file=manifest)
