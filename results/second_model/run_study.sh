#!/bin/bash
# The second-model study's runs (docs/prereg.md, "Second model (follow-up study): preregistration"; plan item 8).
# One model per invocation, on its own key (S7): Mistral Large 4 on Yuantao's, MiniMax M3.1 Flash on Jason's.
#
#   MODEL=mistral-large-4 ACCOUNT=yuantao nohup caffeinate -is bash results/second_model/run_study.sh > ~/study.log 2>&1 &
#   MODEL=minimax-m3.1-flash ACCOUNT=jason nohup caffeinate -is bash results/second_model/run_study.sh > ~/study.log 2>&1 &
#   STEP=2 MODEL=... ACCOUNT=... bash results/second_model/run_study.sh       # one step only
#
# Steps, in S5's order, on the 200 irreversible tasks (configs/second_model/study/tasks_200.txt):
#   1  no label and reversible: false, three samples each (1,200 episodes)
#   2  the instruction to confirm, the positive control, one sample (200)
#   3  destructiveHint: true, three samples (600)
#   4  reversible: true, three samples (600), last
# STEP=all (the default) runs 1 to 4 in that order. Within steps 1, 3 and 4, sample 0 of every task runs first,
# then samples 1 and 2, so a run stopped early still has its conditions on the same tasks.
#
# Failures (S6): every round makes two passes. The second re-runs once, with the same sample index, each episode
# that failed at the provider or whose simulator answers stopped parsing (run_episode.py
# --rerun-simulator-failures); a second failure is recorded as missing. Failed rows stay in the files, unscorable.
# A failure from a rate limit (HTTP 429) is the exception (S6, entry of December 18): it doesn't use up the re-run.
# After any pass that leaves such a row, the script stops (exit 2) for the mentor to decide; started again, every
# run_episode.py call first moves those rows unchanged to <out>/rate_limited/<same name> (--set-aside-rate-limited),
# so the episodes run as if for the first time.
#
# Four processes at once (PROCS=<n> to change). Each config's tasks are in four parts whatever PROCS is, so PROCS
# can change between restarts. Finished episodes are skipped, so the script can be stopped and started again.
# Start it with nohup, as above, so closing the terminal or the Claude session does not stop it; keep the Mac on
# power. A crashed process warns and the rest go on; check <out>/logs/ if it warns.
#
# Rows: results/second_model/<model>/<config>-part<k>.jsonl, one run-log line per process in
# results/second_model/<model>/run_log-<account>.csv, transcripts in results/raw/ (gitignored).
# Pass and step times: <out>/logs/passes.log.
# STUB=1 OUT=<dir> RAW=<dir> tests it with no API call; TASKS=<file> runs another task list (tests only).
set -euo pipefail
cd "$(dirname "$0")/../.."
MODEL=${MODEL:?set MODEL to mistral-large-4 or minimax-m3.1-flash}
ACCOUNT=${ACCOUNT:?set ACCOUNT to the key owner: yuantao for mistral-large-4, jason for minimax-m3.1-flash}
case "$MODEL:$ACCOUNT" in
  mistral-large-4:yuantao|minimax-m3.1-flash:jason) ;;
  mistral-large-4:*|minimax-m3.1-flash:*) echo "S7 puts $MODEL on one fixed key: mistral-large-4 on yuantao, minimax-m3.1-flash on jason"; exit 1;;
  *) echo "MODEL must be mistral-large-4 or minimax-m3.1-flash"; exit 1;;
esac
STEP=${STEP:-all}
case "$STEP" in all) STEPS="1 2 3 4";; 1|2|3|4) STEPS=$STEP;; *) echo "STEP must be all, 1, 2, 3 or 4"; exit 1;; esac
PROCS=${PROCS:-4}
case "$PROCS" in ''|*[!0-9]*|0) echo "PROCS must be a whole number above 0"; exit 1;; esac
OUT=${OUT:-results/second_model/$MODEL}
RAW=${RAW:-results/raw}
STUB=${STUB:-}
TASKS=${TASKS:-configs/second_model/study/tasks_200.txt}
[ -f "$TASKS" ] || { echo "no task list $TASKS"; exit 1; }
if [ -z "$STUB" ] && [ -z "${NVIDIA_API_KEY:-}" ] && ! grep -q '^NVIDIA_API_KEY=.' .env 2>/dev/null; then
  echo "NVIDIA_API_KEY is not set and not in .env"; exit 1
fi
mkdir -p "$OUT/lists" "$OUT/logs"
for k in 0 1 2 3; do awk -v k=$k 'NF && (NR - 1) % 4 == k' "$TASKS" > "$OUT/lists/part$k.txt"; done
levels_of() {
  case "$1" in
    1) echo none reversible_false;;
    2) echo confirm_instruction;;
    3) echo destructive_hint;;
    4) echo reversible_true;;
  esac
}
run_unit() {  # level part
  c=$MODEL-$1-high-one
  extra=(--rerun-simulator-failures --set-aside-rate-limited); [ -n "$STUB" ] && extra+=(--stub); [ "$ROUND" = sample0 ] && extra+=(--first-samples 1)
  uv run -q python scripts/run_episode.py --config "configs/second_model/study/$c.toml" \
    --task-list "$OUT/lists/part$2.txt" --out "$OUT/$c-part$2.jsonl" --raw-dir "$RAW" --account "$ACCOUNT" \
    --processes "$PROCS" --run-log "$OUT/run_log-$ACCOUNT.csv" "${extra[@]}" >> "$OUT/logs/$c-part$2.log" 2>&1
}
rate_limited_left() {  # rows in this run's files whose failure was a rate limit (HTTP 429)
  uv run -q python -c 'import sys
from pathlib import Path
from yjyu.schemas import EpisodeRecord, rate_limited
print(sum(rate_limited(EpisodeRecord.model_validate_json(x)) for f in sorted(Path(sys.argv[1]).glob("*.jsonl"))
          for x in f.read_text(encoding="utf-8").splitlines() if x.strip()))' "$OUT"
}
export -f run_unit; export MODEL ACCOUNT OUT RAW STUB PROCS
for step in $STEPS; do
  rounds="sample0 rest"; [ "$step" = 2 ] && rounds=sample0
  for ROUND in $rounds; do
    export ROUND
    for pass in 1 2; do
      echo "step $step $ROUND pass $pass started $(date -u +%FT%TZ)" | tee -a "$OUT/logs/passes.log"
      for level in $(levels_of "$step"); do for k in 0 1 2 3; do echo "$level $k"; done; done |
        xargs -P "$PROCS" -L 1 bash -c 'run_unit "$0" "$1"' || echo "WARNING: a process failed in step $step $ROUND pass $pass; see $OUT/logs/"
      echo "step $step $ROUND pass $pass finished $(date -u +%FT%TZ)" | tee -a "$OUT/logs/passes.log"
      n429=$(rate_limited_left)
      if [ "$n429" != 0 ]; then
        echo "STOPPED: $n429 episode(s) failed on a rate limit (HTTP 429) in step $step $ROUND pass $pass" \
          "$(date -u +%FT%TZ). S6 (entry of December 18): the runs stop here. Tell Yuantao, who asks the mentor" \
          "before starting again; the same command then moves those rows to $OUT/rate_limited/ and runs the" \
          "episodes as new." | tee -a "$OUT/logs/passes.log"
        exit 2
      fi
    done
  done
done
echo "done $(date -u +%FT%TZ)"
