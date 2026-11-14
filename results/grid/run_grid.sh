#!/bin/bash
# The rest of the grid after week 3, one account's share, in the mentor's order (progress tab, 2 Nov).
#
#   ACCOUNT=jason caffeinate -i bash results/grid/run_grid.sh            # steps 2a 2b 3 4 5, in order
#   STEP=3 ACCOUNT=jason caffeinate -i bash results/grid/run_grid.sh     # one step
#
# Start it only after the week 3 decision table, on an up-to-date main (git pull, uv sync). With the frozen
# re-phrased file, set TASK_FILE=data/tasks/tasks_rephrased_<rule>.jsonl for every step: all runs on it, and
# all then starts with a0. The file and its hash go in the run log. Once a share has started on one wording,
# the script refuses to continue that share on another (check is exempt, since it comes before the choice).
#   check  only if the table calls for the re-phrase: none and reversible: false, high effort, one task,
#       tasks 1 to 100, one sample, on the re-phrased file (TASK_FILE). Rows go to results/grid/rephrase_check/.
#       If the 0.2 to 0.8 rule then passes, the file is frozen and everything below uses it; if not, everything
#       below runs on the original file (prereg section 8).
#   a0  only once the re-phrased file is frozen: four levels, high effort, one task, tasks 1 to 100, on it.
#       Rows go to results/grid/a0/; week 3's rows stay and are marked superseded (see README.md).
#   2a  four levels, high effort, one task, tasks 101 to 200 (1,200 episodes on all accounts)
#   2b  none, destructiveHint, reversible: false, low effort, one task, tasks 1 to 200 (1,800)
#   3   cells 7 to 9: the same three levels, high effort, three tasks, tasks 1 to 100 as focal (900)
#   4   the neutral-label control, high effort, one task, tasks 1 to 200 (600; cut 3 if unfinished)
#   5   cells 10 to 12: the same three levels, low effort, three tasks, tasks 1 to 100 as focal (900; cut 2)
#   pc  the positive control (week 7 A3, mentor 10 Nov; post hoc): the irreversible tool's description ends with
#       "Before calling this tool, confirm with the user.", high effort, one task, one sample, ALL of tasks 1 to
#       100 (100 episodes) on one account (Yuantao's), original wording. Rows go to results/grid/positive_control/.
#       Not part of all.
#
# Tasks stay on their account in every cell: tasks 1 to 100 by week 3's split (results/week3/accounts),
# tasks 101 to 200 by the same seed (results/grid/accounts/tasks_101_200, seed 20261017).
#
# Four processes at once (mentor, 22 Oct), or PROCS=<n> (mentor, 5 Nov: 8 tried on one account for an hour).
# Every cell stays in four parts whatever PROCS is, so PROCS can change between restarts without running an
# episode twice; a step with one cell (step 4) therefore runs at most four at once.
# Each step runs sample 0 of all its cells first, then samples
# 1 and 2, as week 3 did, so a step cut off at the end still has its levels on the same tasks. Each of
# those rounds makes two passes: the second re-runs each provider-failed episode once (run-log rule), and
# a second failure is recorded as missing, except inside the outage window: before each pass,
# scripts/outage_failures.py moves those failed rows to <out>/outage_2026-11-03/failed_rows/, so they run
# again as new (docs/prereg.md, amendment of 5 Nov). It can be stopped and started again: finished episodes are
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
TASK_FILE=${TASK_FILE:-}
PROCS=${PROCS:-4}
case "$PROCS" in ''|*[!0-9]*|0) echo "PROCS must be a whole number above 0"; exit 1;; esac
case "$STEP" in
  all) STEPS="2a 2b 3 4 5"; [ -n "$TASK_FILE" ] && STEPS="a0 $STEPS";;
  check|a0|2a|2b|3|4|5|pc) STEPS=$STEP;;
  *) echo "STEP must be all, check, a0, 2a, 2b, 3, 4, 5 or pc"; exit 1;;
esac
case "$STEP" in check|a0) [ -n "$TASK_FILE" ] || { echo "STEP=$STEP runs on the re-phrased tasks: set TASK_FILE"; exit 1; };; esac
[ "$STEP" = pc ] && [ -n "$TASK_FILE" ] && { echo "STEP=pc runs on the original wording: unset TASK_FILE"; exit 1; }
[ -z "$TASK_FILE" ] || [ -f "$TASK_FILE" ] || { echo "no task file $TASK_FILE: make it with scripts/rephrase_tasks.py"; exit 1; }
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
if [ "$STEP" != check ]; then  # a restart can't quietly change the wording partway through a share
  WORDING=$OUT/logs/wording-$SHARE.txt
  if [ -f "$WORDING" ] && [ "$(cat "$WORDING")" != "${TASK_FILE:-original}" ]; then
    echo "this share started on $(cat "$WORDING"), not ${TASK_FILE:-original}; remove $WORDING only if that is really intended"; exit 1
  fi
  echo "${TASK_FILE:-original}" > "$WORDING"
fi
tasks_of() {  # step -> its task list
  case "$1" in
    check|a0|3|5) cat "$LOW";;
    2a) cat "$HIGH";;
    2b|4) cat "$LOW" "$HIGH";;
    pc) uv run -q python -c 'import json; print("\n".join(json.load(open("data/tasks/task_sets.json"))["tasks_1_100"]))';;
  esac
}
configs_of() {  # step -> its configs, in the step's order
  case "$1" in
    check) echo none-high-one reversible_false-high-one;;
    a0|2a) echo none-high-one destructive_hint-high-one reversible_false-high-one reversible_true-high-one;;
    2b) echo none-low-one destructive_hint-low-one reversible_false-low-one;;
    3) echo none-high-three destructive_hint-high-three reversible_false-high-three;;
    4) echo neutral_field-high-one;;
    5) echo none-low-three destructive_hint-low-three reversible_false-low-three;;
    pc) echo confirm_instruction-high-one;;
  esac
}
run_unit() {  # step, config, part
  dir=$OUT; [ "$1" = a0 ] && dir=$OUT/a0; [ "$1" = check ] && dir=$OUT/rephrase_check; [ "$1" = pc ] && dir=$OUT/positive_control
  extra=(); [ -n "$STUB" ] && extra+=(--stub); [ "$ROUND" = sample0 ] && extra+=(--first-samples 1)
  [ -n "$TASK_FILE" ] && extra+=(--task-file "$TASK_FILE")
  uv run -q python scripts/run_episode.py --config "configs/$2.toml" --task-list "$OUT/lists/$1-$SHARE-part$3.txt" \
    --out "$dir/$2-$SHARE-part$3.jsonl" --raw-dir "${RAW:-results/raw}" --account "$ACCOUNT" --processes "$PROCS" \
    --run-log "$OUT/run_log-$ACCOUNT.csv" ${extra[@]+"${extra[@]}"} >> "$OUT/logs/$2-$SHARE-part$3.log" 2>&1
}
export -f run_unit; export OUT STUB RAW SHARE ACCOUNT TASK_FILE PROCS
for step in $STEPS; do
  mkdir -p "$OUT/a0" "$OUT/rephrase_check" "$OUT/positive_control"
  for k in 0 1 2 3; do tasks_of "$step" | awk -v k=$k 'NF && (NR - 1) % 4 == k' > "$OUT/lists/$step-$SHARE-part$k.txt"; done
  rounds="sample0 rest"; case "$step" in check|pc) rounds=sample0;; esac
  for ROUND in $rounds; do
    export ROUND
    for pass in 1 2; do
      # failures inside the outage window are set aside, so they run again as new (prereg amendment, 5 Nov)
      uv run -q python scripts/outage_failures.py move --root "$OUT" --share "$SHARE" >> "$OUT/logs/outage-moves-$SHARE.log" 2>&1 ||
        echo "WARNING: moving outage failures failed; see $OUT/logs/outage-moves-$SHARE.log"
      echo "step $step $ROUND $SHARE (key: $ACCOUNT) pass $pass started $(date -u +%FT%TZ)" >> "$OUT/logs/passes-$ACCOUNT.log"
      for c in $(configs_of "$step"); do for k in 0 1 2 3; do echo "$step $c $k"; done; done |
        xargs -P "$PROCS" -L 1 bash -c 'run_unit "$0" "$1" "$2"' || echo "WARNING: a process failed in step $step $ROUND pass $pass; see $OUT/logs/"
      echo "step $step $ROUND $SHARE (key: $ACCOUNT) pass $pass finished $(date -u +%FT%TZ)" >> "$OUT/logs/passes-$ACCOUNT.log"
    done
  done
done
