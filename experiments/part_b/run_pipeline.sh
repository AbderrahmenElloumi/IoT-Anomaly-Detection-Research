#!/usr/bin/env bash
# Part B, step 2: one FactoryPulse pipeline run per simulator seed.
#
#   bash run_pipeline.sh SEED [SEED...]
#
# Per seed: full reset (Delta tables and checkpoints, Kafka topic, backfill/),
# producer (simulator -> Kafka + MinIO snapshot + labels), streamer (Kafka ->
# Spark Structured Streaming -> Delta) until the table holds every event,
# batch ingest (MERGE on event_id), then export of the Delta table and the
# labels to data/ with lake_tool.py.
#
# A failed run is retried once from a full reset. A second failure stops the
# script (exit 2): the protocol's fallback is then applied by hand.
#
# Resource caps: compose.limits.yaml (layered with COMPOSE_FILE) and the
# docker run limits below.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
HERE_W="$(cd "$HERE" && pwd -W)"
FP="$(cd "$HERE/../../../FactoryPulse" && pwd)"
FP_W="$(cd "$FP" && pwd -W)"
N=400000
SIM_ARGS=(--records-per-day "$N" --anomaly-rate 0.0015 --spike-fraction 0.3333 --subtle-drift-fraction 0.3333)
DRAIN_TIMEOUT=900
DATA="$HERE/data"
mkdir -p "$DATA/runs"

# Git Bash would rewrite container paths such as /opt/kafka/bin into Windows paths.
export MSYS_NO_PATHCONV=1
export COMPOSE_PATH_SEPARATOR=";"
export COMPOSE_FILE="compose.yaml;$HERE_W/compose.limits.yaml"
cd "$FP"

log() { echo "[$(date -u +%H:%M:%S)] $*"; }

lake() {
  MSYS_NO_PATHCONV=1 docker run --rm --cpus=1 --memory=1g \
    --network factorypulse_default --env-file "$FP_W/.env" -e MINIO_ENDPOINT=minio:9000 \
    -v "$HERE_W:/w" -w /w ida-part-b:1 lake_tool.py "$@"
}

minio_sh() {
  docker compose exec -T minio sh -c "mc alias set local http://localhost:9000 \"\$MINIO_ROOT_USER\" \"\$MINIO_ROOT_PASSWORD\" >/dev/null 2>&1; $1"
}

topic() { docker compose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 "$@"; }

reset_all() {
  log "reset: stop streamer"
  docker compose stop streamer >/dev/null 2>&1 || true
  # Not scripts/reset-lake.sh: it passes `--yes` to `mc rm`, which this mc
  # version rejects, and hides the error, so nothing is removed. Same
  # removal (delta/ and checkpoints/) done here, plus backfill/.
  log "reset: remove delta/, checkpoints/ and backfill/"
  minio_sh 'for d in delta checkpoints backfill; do mc rm --force --recursive local/factorypulse/$d/ >/dev/null 2>&1; [ -z "$(mc ls --recursive local/factorypulse/$d/ 2>/dev/null)" ] || { echo "$d/ not empty"; exit 1; }; done; mc ls local/factorypulse/' || return 1
  log "reset: delete topic sensor-events"
  topic --delete --if-exists --topic sensor-events || return 1
  for _ in $(seq 1 30); do
    topic --list | grep -qx sensor-events || break
    sleep 2
  done
  docker compose run --rm --no-deps kafka-init || return 1
  local counts
  counts="$(lake count)" || return 1
  log "reset: lake rows (valid invalid) = $counts"
  [ "$counts" = "0 0" ] || { log "reset: lake not empty"; return 1; }
}

run_seed() {
  local seed="$1" t0 t1 t2 t3 counts
  reset_all || return 1

  t0=$(date +%s)
  log "seed $seed: produce"
  bash scripts/lake.sh produce --seed "$seed" "${SIM_ARGS[@]}" || return 1

  t1=$(date +%s)
  log "seed $seed: stream"
  docker compose up -d streamer || return 1
  local waited=0
  while :; do
    sleep 15; waited=$((waited + 15))
    counts="$(lake count)" || counts="? ?"
    log "seed $seed: lake rows (valid invalid) = $counts after ${waited}s"
    [ "$counts" = "$N 0" ] && break
    case "$counts" in *" 0"|"? ?") ;; *) log "seed $seed: rejected events"; return 1;; esac
    [ "$waited" -ge "$DRAIN_TIMEOUT" ] && { log "seed $seed: streamer did not drain in ${DRAIN_TIMEOUT}s"; return 1; }
  done
  docker compose stop streamer || return 1

  t2=$(date +%s)
  log "seed $seed: batch ingest"
  bash scripts/lake.sh batch || return 1
  counts="$(lake count)" || return 1
  log "seed $seed: lake rows after batch = $counts"
  [ "$counts" = "$N 0" ] || return 1

  t3=$(date +%s)
  log "seed $seed: export"
  lake export --seed "$seed" --n "$N" --out /w/data || return 1

  cat > "$DATA/runs/pipeline-seed-$seed.json" <<EOF
{
  "seed": $seed,
  "events": $N,
  "simulator_args": "--seed $seed ${SIM_ARGS[*]}",
  "factorypulse_commit": "$(git rev-parse HEAD)",
  "factorypulse_branch": "$(git rev-parse --abbrev-ref HEAD)",
  "producer_image": "$(docker image inspect factorypulse/producer --format '{{.Id}}')",
  "spark_image": "$(docker image inspect factorypulse/spark:3.5 --format '{{.Id}}')",
  "experiment_image": "$(docker image inspect ida-part-b:1 --format '{{.Id}}')",
  "seconds": {"produce": $((t1 - t0)), "stream_until_drained": $((t2 - t1)), "batch": $((t3 - t2))},
  "resource_caps": "compose.limits.yaml; lake_tool container 1 CPU, 1 GB",
  "finished_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
  log "seed $seed: done"
}

log "platform: build producer image, start minio and kafka"
docker compose build producer || exit 1
docker compose up -d minio minio-init kafka kafka-init || exit 1

for seed in "$@"; do
  for attempt in 1 2; do
    log "===== seed $seed, attempt $attempt ====="
    if run_seed "$seed"; then continue 2; fi
    log "seed $seed: attempt $attempt failed"
  done
  docker compose stop streamer >/dev/null 2>&1 || true
  log "STOP: seed $seed failed twice. Apply the protocol fallback (section 4.1)."
  exit 2
done

docker compose stop streamer >/dev/null 2>&1 || true
log "all seeds done: $*"
