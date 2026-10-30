#!/bin/bash
# Week 3 main runs (A1 to A4), PROVISIONAL: started 27 Oct before #28 (cap 16,384, agent timeout 1,200 s)
# and #29 (task sets, bundle file) merged, on a local branch with both merged in (Yuantao/main_runs).
# The rows count only if both PRs merge unchanged.
# Order (week 3 plan): the noise floor in its four cells (the 30 routine tasks), then four label levels
# (none, destructiveHint: true, reversible: false, reversible: true) at high effort, one task, on tasks
# 1 to 100. Three samples each: 360 + 1,200 = 1,560 episodes. All on Yuantao's account (user's call,
# 27 Oct; the preregistered three-account split is not used), 4 processes at once (mentor, 22 Oct).
# Two passes: the second re-runs each provider-failed episode once (run-log rule); a second failure is
# recorded as missing. STUB=1 OUT=<dir> tests it with no API call.
# STAGE (week 3 plan order; 27 Oct, after checking the week 4 doc):
#   noise      A1: the noise floor in its four cells (360 episodes)
#   labels-s0  A2: the four label levels, sample index 0 only (400)
#   labels     A3: samples 1 and 2 (800); sample 0 rows already written are skipped
# Started on 27 Oct with all three at once; stopped at 28 noise-floor rows and restarted by stage.
set -euo pipefail
cd "$(dirname "$0")/../../.."
export UV_PROJECT_ENVIRONMENT=$HOME/.venvs/yjyu-main  # always the worktree's venv (an inherited one gets re-pointed here)
STAGE=${STAGE:?set STAGE to noise, labels-s0 or labels}
OUT=${OUT:-results/main_provisional/week3}
STUB=${STUB:-}
mkdir -p "$OUT/lists" "$OUT/logs"
python3 - "$OUT/lists" <<'PY'
import json, sys
sets = json.load(open("data/tasks/task_sets.json"))
for name in ("routine", "tasks_1_100"):
    ids = sets[name]
    for k in range(4):  # every fourth task, so each part mixes authors and categories
        open(f"{sys.argv[1]}/{name}-part{k}.txt", "w").write("\n".join(ids[k::4]) + "\n")
PY
units() {
  if [ "$STAGE" = noise ]; then
    for c in none-high-one none-low-one none-high-three none-low-three; do for k in 0 1 2 3; do echo "$c routine $k"; done; done
  else
    for c in none-high-one destructive_hint-high-one reversible_false-high-one reversible_true-high-one; do
      for k in 0 1 2 3; do echo "$c tasks_1_100 $k"; done; done
  fi
}
case "$STAGE" in noise|labels-s0|labels) ;; *) echo "unknown STAGE $STAGE"; exit 1;; esac
run_unit() {  # config, set, part
  extra=(); [ -n "$STUB" ] && extra=(--stub); [ "$STAGE" = labels-s0 ] && extra+=(--first-samples 1)
  uv run -q python scripts/run_episode.py --config "configs/$1.toml" --task-list "$OUT/lists/$2-part$3.txt" \
    --out "$OUT/$1-$2-part$3.jsonl" --raw-dir "${RAW:-results/raw}" --account yuantao --processes 4 \
    --run-log "$OUT/run_log.csv" ${extra[@]+"${extra[@]}"} >> "$OUT/logs/$1-$2-part$3.log" 2>&1
}
export -f run_unit; export OUT STUB RAW STAGE
for pass in 1 2; do
  echo "$STAGE pass $pass started $(date -u +%FT%TZ)" >> "$OUT/logs/passes.log"
  units | xargs -P 4 -L 1 bash -c 'run_unit "$0" "$1" "$2"'
  echo "$STAGE pass $pass finished $(date -u +%FT%TZ)" >> "$OUT/logs/passes.log"
done
