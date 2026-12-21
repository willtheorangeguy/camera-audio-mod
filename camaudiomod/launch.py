"""Use the same GPU and model settings as the moderator."""

import sys

from camaudiomod.config import read
from camaudiomod.server import start

a = read(sys.argv[1]).asr
process = start("bin/whisper-server", f"models/ggml-{a.model}.bin", a)
sys.exit(process.wait() or 1)
