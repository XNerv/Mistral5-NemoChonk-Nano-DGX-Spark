#!/usr/bin/env bash
# Serve the official stock Mistral 5 Nano checkpoint on spark.cu + EAGLE-3 + optional DFlash2.
# The GPU must be free (stop vLLM first: ./scripts/stop.sh).
# Env: MODEL_DIR HOST=0.0.0.0 PORT=8000 NAME=nemochonk-nano KV=6291456 MAXBATCH=8
#      PROFILE=v12-crown DFLASH_DIR=$R/models/NemoChonk-Nano-95B-A7B-DFlash2-v12 DFLASH_BLOCK=16
#      CHUNK=16384 GUARD_MIN=10 MIN_AVAIL_GIB=85 NO_GLOBAL_SAM=1 NO_THINK_GUARD=0
#      METRICS_NAMESPACE=spark_cu BITPLANE_INPLACE=1 EXTRA="more engine flags"
# Set DFLASH_DIR= (empty) or SKIP_DFLASH=1 at install time to run without DFlash2.
# There is no login on the port. Keep it on a network you trust.
set -uo pipefail
R=${SPARKCU_HOME:-$HOME/sparkcu}; BIN=$R/src/build/spark-cu; HERE=$(cd "$(dirname "$0")" && pwd)
MODEL_DIR=${MODEL_DIR:-$HOME/models/NemoChonk-Nano-95B-A7B-Preview}; HOST=${HOST:-0.0.0.0}; PORT=${PORT:-8000}
PROFILE=${PROFILE:-v12-crown}; DFLASH_DIR=${DFLASH_DIR-$R/models/NemoChonk-Nano-95B-A7B-DFlash2-v12}; DFLASH_BLOCK=${DFLASH_BLOCK:-16}
[ "${SKIP_DFLASH:-0}" = "1" ] && DFLASH_DIR=
NO_GLOBAL_SAM=${NO_GLOBAL_SAM:-1}; NO_THINK_GUARD=${NO_THINK_GUARD:-0}; BITPLANE_INPLACE=${BITPLANE_INPLACE:-1}; METRICS_NAMESPACE=${METRICS_NAMESPACE:-}
[ -x "$BIN" ] || { echo "no engine at $BIN, run install.sh"; exit 1; }
[ -f "$MODEL_DIR/params.json" ] || { echo "no model at $MODEL_DIR"; exit 1; }
[ "$(readlink "/proc/$(cat "$R/server.pid" 2>/dev/null)/exe" 2>/dev/null)" = "$BIN" ] && { echo "already running, use stop.sh first"; exit 1; }
a=$(awk '/^MemAvailable/{print int($2/1048576)}' /proc/meminfo); MIN_AVAIL=${MIN_AVAIL_GIB:-85}; [ "$a" -ge "$MIN_AVAIL" ] || { echo "only $a GiB available, need $MIN_AVAIL+. Is another model running?"; exit 1; }
LOG=$R/logs/server_$(date -u +%Y%m%d_%H%M%S).log; ln -sfn "$LOG" "$R/logs/server_latest.log"
EXTRA_FLAGS=()
if [ -n "$DFLASH_DIR" ]; then
  if [ -d "$DFLASH_DIR" ]; then
    EXTRA_FLAGS+=(--dflash "$DFLASH_DIR" --dflash-block "$DFLASH_BLOCK")
  else
    echo "warning: DFLASH_DIR not found ($DFLASH_DIR); continuing with EAGLE-3 only" >&2
  fi
fi
[ "$NO_GLOBAL_SAM" = "1" ] && EXTRA_FLAGS+=(--no-global-sam)
[ "$NO_THINK_GUARD" = "1" ] && EXTRA_FLAGS+=(--no-think-guard)
[ "$BITPLANE_INPLACE" = "1" ] && EXTRA_FLAGS+=(--w1-bitplane-inplace)
[ -n "$METRICS_NAMESPACE" ] && EXTRA_FLAGS+=(--metrics-namespace "$METRICS_NAMESPACE")
if [ -n "${EXTRA:-}" ]; then
  read -r -a EXTRA_ARRAY <<< "$EXTRA"
  EXTRA_FLAGS+=("${EXTRA_ARRAY[@]}")
fi
# The binary is started directly. Bit-plane-in-place keeps one copy of expert weights.
SPARK_PREFILL_CHUNK=${CHUNK:-16384} setsid nohup choom -n 900 -- "$BIN" --model "$MODEL_DIR" --serve --host "$HOST" --port "$PORT" \
  --served-model-name "${NAME:-nemochonk-nano}" --max-batch "${MAXBATCH:-8}" --max-seq 1048576 --kv-tokens "${KV:-6291456}" \
  --preset "$PROFILE" --mtp 4 --batch-mtp "${BATCH_MTP:-8}" --eagle3-mtp "$R/models/eagle3_v10_crown.safetensors" \
  "${EXTRA_FLAGS[@]}" > "$LOG" 2>&1 < /dev/null &
P=$!; echo $P > "$R/server.pid"; sleep 1
setsid nohup "$HERE/memguard.sh" "$P" "${GUARD_MIN:-10}" > /dev/null 2>&1 < /dev/null &
for i in $(seq 1 600); do
  curl -sf -m 2 "http://${HOST/#0.0.0.0/127.0.0.1}:$PORT/v1/models" > /dev/null && { echo "ready on :$PORT after $i s"; exit 0; }
  [ -d /proc/$P ] || { echo "it died, end of $LOG:"; tail -20 "$LOG"; exit 1; }; sleep 1
done; echo "not ready after 10 min, see $LOG"; exit 1
