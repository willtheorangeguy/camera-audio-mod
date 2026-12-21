#!/usr/bin/env bash
set -euo pipefail
cd "${PREFIX:-/opt/camera-moderator}"
mkdir -p models
export TORCH_HOME=$PWD/models/torch HF_HOME=$PWD/models/hf
if (( $# == 0 )); then set -- small.en; fi
for model in "$@"; do
 case "$model" in small.en|base.en|small|large-v3-turbo) ;; *) exit 2;; esac
 file="ggml-$model.bin"
 url=https://huggingface.co/ggerganov/whisper.cpp
 expected=$(curl -fsSL "https://huggingface.co/api/models/ggerganov/whisper.cpp?blobs=true" | .venv/bin/python -c 'import json,sys;print(next(f["lfs"]["sha256"] for f in json.load(sys.stdin)["siblings"] if f["rfilename"]==sys.argv[1]))' "$file")
 if ! echo "$expected  models/$file" | sha256sum -c --status; then
  curl -fL --retry 4 -o "models/$file.part" "$url/resolve/main/$file"
  echo "$expected  models/$file.part" | sha256sum -c -
  mv "models/$file.part" "models/$file"
 fi
done
.venv/bin/python - <<'PY'
import torch
from detoxify import Detoxify
from detoxify.detoxify import MODEL_URLS
from silero_vad import load_silero_vad
torch.hub.load_state_dict_from_url(MODEL_URLS["unbiased"],check_hash=True,weights_only=True,map_location="cpu")
import hashlib
from pathlib import Path
with (Path(torch.hub.get_dir())/"checkpoints/toxic_debiased-c7548aa0.ckpt").open("rb") as file:
    if hashlib.file_digest(file,"sha256").hexdigest()!="c7548aa09468726af4cfdd0959912467784de4a076786913ada9f0f21b68f60d":
        raise RuntimeError("Unexpected Detoxify checkpoint")
load_silero_vad()
print(Detoxify("unbiased",device="cpu").predict("Test sentence.").keys())
PY
chmod -R a+rX models
