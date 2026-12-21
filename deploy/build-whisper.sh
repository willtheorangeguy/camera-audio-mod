#!/usr/bin/env bash
set -euo pipefail
prefix=${1:-/opt/camera-moderator}
export PATH=/usr/local/cuda-12.9/bin:$PATH
nvcc --version | grep 'release 12.9,'
src=$(mktemp -d)
git clone --depth 1 --branch v1.8.2 https://github.com/ggml-org/whisper.cpp.git "$src/whisper"
cd "$src/whisper"
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=61 -DGGML_NATIVE=OFF \
  -DBUILD_SHARED_LIBS=OFF -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_SERVER=ON
cmake --build build --target whisper-server -j "${BUILD_JOBS:-3}"
install -Dm755 build/bin/whisper-server "$prefix/bin/whisper-server"
cuobjdump --list-elf "$prefix/bin/whisper-server" | grep sm_61 > /dev/null
echo "Verified sm_61. Build tree retained at $src"
