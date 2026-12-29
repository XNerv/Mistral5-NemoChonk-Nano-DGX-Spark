#!/usr/bin/env bash
# Build spark.cu v12 and fetch its EAGLE-3 and DFlash2 drafters. Needs CUDA 13 (nvcc), g++, git, and the `hf` CLI.
#   SPARKCU_HOME=~/sparkcu ./scripts/sparkcu/install.sh
#   SPARKCU_REF=81b3420689d0e4945040058adf6470c7bc81ddcb ./scripts/sparkcu/install.sh  # rollback
#   SKIP_DFLASH=1 ./scripts/sparkcu/install.sh  # fine-tunes that must not use DFlash2
set -euo pipefail
R=${SPARKCU_HOME:-$HOME/sparkcu}; C=${SPARKCU_REF:-v12.0.0}; HERE=$(cd "$(dirname "$0")" && pwd)
PATCH="$HERE/patches/sparkdash-aliases-v12.patch"
export PATH=${CUDA_BIN:-/usr/local/cuda-13.0/bin}:$PATH
mkdir -p "$R/models" "$R/logs"
[ -d "$R/src/.git" ] || git clone https://github.com/andginja/spark.cu.git "$R/src"
# Remove a previously applied compatibility patch before changing refs.
if [ -d "$R/src/.git" ] && git -C "$R/src" apply --reverse --check "$PATCH" >/dev/null 2>&1; then
  git -C "$R/src" apply --reverse "$PATCH"
fi
git -C "$R/src" fetch --tags --quiet
git -C "$R/src" checkout -q "$C"
SHA=$(git -C "$R/src" rev-parse HEAD)
case "$SHA" in
  ec12ecead8182401eb5ea7a41566a8206ce788d8)
    if git -C "$R/src" apply --reverse --check "$PATCH" >/dev/null 2>&1; then
      echo "sparkDash aliases already applied"
    elif git -C "$R/src" apply --check "$PATCH" >/dev/null 2>&1; then
      git -C "$R/src" apply "$PATCH"
    else
      echo "sparkDash alias patch does not apply to $SHA" >&2
      exit 1
    fi
    ;;
  *)
    echo "sparkDash aliases patch skipped for $SHA (v12 only)"
    ;;
esac
make -C "$R/src" -j"${JOBS:-2}"          # low JOBS on purpose: avoid exhausting Spark memory during a build
hf download andginja/Mistral-5-Nano-95B-A7B-EAGLE3-3Tap eagle3_v10_crown.safetensors --revision e325da65 --local-dir "$R/models"
echo "760af9a92dc1ac49bbf34ac25b2d731f22c55d23125049b877b6d2e655bd19d3  $R/models/eagle3_v10_crown.safetensors" | sha256sum -c
if [ "${SKIP_DFLASH:-0}" != "1" ]; then
  DFLASH_DIR=${DFLASH_DIR:-$R/models/NemoChonk-Nano-95B-A7B-DFlash2-v12}
  hf download andginja/NemoChonk-Nano-95B-A7B-DFlash2-v12 --local-dir "$DFLASH_DIR"
  echo "4cf4df2b8e83dbbb3de733df114b999431195db9cdde37728b80c896111644d7  $DFLASH_DIR/model.safetensors" | sha256sum -c
else
  echo "SKIP_DFLASH=1: DFlash2 download skipped"
fi
echo "done. Next: MODEL_DIR=/path/to/stock/weights ./scripts/sparkcu/start.sh"
