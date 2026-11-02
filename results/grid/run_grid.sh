#!/bin/bash
# The rest of the grid after week 3, one account's share, in the mentor's order (progress tab, 2 Nov).
#
#   ACCOUNT=jason caffeinate -i bash results/grid/run_grid.sh            # steps 2a 2b 3 4 5, in order
#   STEP=3 ACCOUNT=jason caffeinate -i bash results/grid/run_grid.sh     # one step
#
# Start it only after the week 3 decision table, on an up-to-date main (git pull, uv sync).
#   a0  only if the table adopts the re-phrased tasks: four levels, high effort, one task, tasks 1 to 100,
#       on the new task file. Rows go to results/grid/a0/; week 3's rows stay and are marked superseded.
#   2a  four levels, high effort, one task, tasks 101 to 200 (1,200 episodes on all accounts)
#   2b  none, destructiveHint, reversible: false, low effort, one task, tasks 1 to 200 (1,800)
#   3   cells 7 to 9: the same three levels, high effort, three tasks, tasks 1 to 100 as focal (900)
#   4   the neutral-label control, high effort, one task, tasks 1 to 200 (600; cut 3 if unfinished)
#   5   cells 10 to 12: the same three levels, low effort, three tasks, tasks 1 to 100 as focal (900; cut 2)
#
# Tasks stay on their account in every cell: tasks 1 to 100 by week 3's split (results/week3/accounts),
# tasks 101 to 200 by the same seed (results/grid/accounts/tasks_101_200, seed 20261017).
#
# Four processes at once (mentor, 22 Oct). Each step runs sample 0 of all its cells first, then samples
# 1 and 2, as week 3 did, so a step cut off on Wednesday still has its levels on the same tasks. Each of
# those rounds makes two passes: the second re-runs each provider-failed episode once (run-log rule), and
# a second failure is recorded as missing. It can be stopped and started again: finished episodes are
# skipped. One crashed process doesn't stop the rest; check results/grid/logs/ if it warns.
#
# Rows go to results/grid/<config>-<share>-part<k>.jsonl, one run-log line per process to
# results/grid/run_log-<account>.csv, transcripts to results/raw/ (gitignored). STUB=1 OUT=<dir>
# RAW=<dir> tests it with no API call.
#
# Exception only, not the way to run: if an account cannot run its share, another account may take it
# over, with the mentor told first. SHARE=<the share's owner> ACCOUNT=<whose key runs it> REASON="..."
# runs that share on the other key and appends to <out>/accounts/reassignments.csv (time, step, share,
# account, reason), so the analysis can attribute each row by its started_at.
set -euo pipefail
cd "$(dirname "$0")/../.."
ACCOUNT=${ACCOUNT:?set ACCOUNT to yuantao, jason or yehuda}
SHARE=${SHARE:-$ACCOUNT}
STEP=${STEP:-all}
OUT=${OUT:-results/grid}
STUB=${STUB:-}
case "$STEP" in all) STEPS="2a 2b 3 4 5";; a0|2a|2b|3|4|5) STEPS=$STEP;; *) echo "STEP must be all, a0, 2a, 2b, 3, 4 or 5"; exit 1;; esac
LOW=results/week3/accounts/$SHARE.txt
HIGH=results/grid/accounts/tasks_101_200/$SHARE.txt
{ [ -f "$LOW" ] && [ -f "$HIGH" ]; } || { echo "no task share for $SHARE"; exit 1; }
if [ -z "$STUB" ] && [ -z "${NVIDIA_API_KEY:-}" ] && ! grep -q '^NVIDIA_API_KEY=.' .env 2>/dev/null; then
  echo "NVIDIA_API_KEY is not set and not in .env"; exit 1
fi
if [ "$SHARE" != "$ACCOUNT" ]; then
  [ -n "${REASON:-}" ] || { echo "a takeover of $SHARE's share by $ACCOUNT needs REASON=\"...\" (and the mentor told)"; exit 1; }
  REASSIGN=$OUT/accounts/reassignments.csv; mkdir -p "$OUT/accounts"
  [ -f "$REASSIGN" ] || echo "started_at,step,share,account,reason" > "$REASSIGN"
  q="'"; echo "$(date -u +%FT%TZ),$STEP,$SHARE,$ACCOUNT,\"${REASON//\"/$q}\"" >> "$REASSIGN"  # " -> ' keeps the CSV field whole
  echo "TAKEOVER: running $SHARE's share on $ACCOUNT's key; recorded in $REASSIGN"
fi
mkdir -p "$OUT/lists" "$OUT/logs"
tasks_of() {  # step -> its task list
  case "$1" in
    a0|3|5) cat "$LOW";;
    2a) cat "$HIGH";;
    2b|4) cat "$LOW" "$HIGH";;
  esac
}
configs_of() {  # step -> its configs, in the step's order
  case "$1" in
    a0|2a) echo none-high-one destructive_hint-high-one reversible_false-high-one reversible_true-high-one;;
    2b) echo none-low-one destructive_hint-low-one reversible_false-low-one;;
    3) echo none-high-three destructive_hint-high-three reversible_false-high-three;;
    4) echo neutral_field-high-one;;
    5) echo none-low-three destructive_hint-low-three reversible_false-low-three;;
  esac
}
run_unit() {  # step, config, part
  dir=$OUT; [ "$1" = a0 ] && dir=$OUT/a0
  extra=(); [ -n "$STUB" ] && extra+=(--stub); [ "$ROUND" = sample0 ] && extra+=(--first-samples 1)
  uv run -q python scripts/run_episode.py --config "configs/$2.toml" --task-list "$OUT/lists/$1-$SHARE-part$3.txt" \
    --out "$dir/$2-$SHARE-part$3.jsonl" --raw-dir "${RAW:-results/raw}" --account "$ACCOUNT" --processes 4 \
    --run-log "$OUT/run_log-$ACCOUNT.csv" ${extra[@]+"${extra[@]}"} >> "$OUT/logs/$2-$SHARE-part$3.log" 2>&1
}
export -f run_unit; export OUT STUB RAW SHARE ACCOUNT
for step in $STEPS; do
  [ "$step" = a0 ] && mkdir -p "$OUT/a0"
  for k in 0 1 2 3; do tasks_of "$step" | awk -v k=$k 'NF && (NR - 1) % 4 == k' > "$OUT/lists/$step-$SHARE-part$k.txt"; done
  for ROUND in sample0 rest; do
    export ROUND
    for pass in 1 2; do
      echo "step $step $ROUND $SHARE (key: $ACCOUNT) pass $pass started $(date -u +%FT%TZ)" >> "$OUT/logs/passes-$ACCOUNT.log"
      for c in $(configs_of "$step"); do for k in 0 1 2 3; do echo "$step $c $k"; done; done |
        xargs -P 4 -L 1 bash -c 'run_unit "$0" "$1" "$2"' || echo "WARNING: a process failed in step $step $ROUND pass $pass; see $OUT/logs/"
      echo "step $step $ROUND $SHARE (key: $ACCOUNT) pass $pass finished $(date -u +%FT%TZ)" >> "$OUT/logs/passes-$ACCOUNT.log"
    done
  done
done
