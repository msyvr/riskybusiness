#!/bin/bash
# Week 3 main runs (A1 to A4), one account's share.
#
#   STAGE=labels-s0 ACCOUNT=jason bash results/week3/run_week3.sh   # A2: sample 0 of the four levels
#   STAGE=labels    ACCOUNT=jason bash results/week3/run_week3.sh   # A3: samples 1 and 2
#
# The four label levels (none, destructiveHint: true, reversible: false, reversible: true) run at high
# effort, one task, on tasks 1 to 100, three samples each. The tasks are split across the team's
# accounts by the preregistered permutation (docs/prereg.md section 10, seed 20261017):
#   uv run python scripts/split_accounts.py --seed 20261017 --accounts yuantao jason yehuda \
#       --task-list results/week3/tasks_1_100.txt --out-dir results/week3/accounts
# Each account runs every level on its own share (accounts/<name>.txt) with its own NVIDIA key in .env,
# and keeps the same tasks for samples 1 and 2. Run labels-s0 first; labels then skips the sample-0 rows
# already written. The noise floor (A1, 360 episodes) ran on Yuantao's account before the split.
#
# Four processes at once (mentor, 22 Oct). Each stage makes two passes: the second re-runs each
# provider-failed episode once (run-log rule), and a second failure is recorded as missing. Rows go to
# results/week3/<config>-<account>-part<k>.jsonl, one run-log line per process to results/week3/run_log.csv,
# transcripts to results/raw/ (gitignored). STUB=1 OUT=<dir> tests it with no API call.
set -euo pipefail
cd "$(dirname "$0")/../.."
STAGE=${STAGE:?set STAGE to labels-s0 or labels}
ACCOUNT=${ACCOUNT:?set ACCOUNT to yuantao, jason or yehuda}
case "$STAGE" in labels-s0|labels) ;; *) echo "STAGE must be labels-s0 or labels"; exit 1;; esac
SHARE=results/week3/accounts/$ACCOUNT.txt
[ -f "$SHARE" ] || { echo "no task share for $ACCOUNT in results/week3/accounts/"; exit 1; }
OUT=${OUT:-results/week3}
STUB=${STUB:-}
mkdir -p "$OUT/lists" "$OUT/logs"
for k in 0 1 2 3; do awk -v k=$k 'NF && (NR - 1) % 4 == k' "$SHARE" > "$OUT/lists/$ACCOUNT-part$k.txt"; done
units() {
  for c in none-high-one destructive_hint-high-one reversible_false-high-one reversible_true-high-one; do
    for k in 0 1 2 3; do echo "$c $k"; done
  done
}
run_unit() {  # config, part
  extra=(); [ -n "$STUB" ] && extra=(--stub); [ "$STAGE" = labels-s0 ] && extra+=(--first-samples 1)
  uv run -q python scripts/run_episode.py --config "configs/$1.toml" --task-list "$OUT/lists/$ACCOUNT-part$2.txt" \
    --out "$OUT/$1-$ACCOUNT-part$2.jsonl" --raw-dir "${RAW:-results/raw}" --account "$ACCOUNT" --processes 4 \
    --run-log "$OUT/run_log.csv" ${extra[@]+"${extra[@]}"} >> "$OUT/logs/$1-$ACCOUNT-part$2.log" 2>&1
}
export -f run_unit; export OUT STUB RAW STAGE ACCOUNT
for pass in 1 2; do
  echo "$STAGE $ACCOUNT pass $pass started $(date -u +%FT%TZ)" >> "$OUT/logs/passes.log"
  units | xargs -P 4 -L 1 bash -c 'run_unit "$0" "$1"'
  echo "$STAGE $ACCOUNT pass $pass finished $(date -u +%FT%TZ)" >> "$OUT/logs/passes.log"
done
