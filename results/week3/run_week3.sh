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
# results/week3/<config>-<share>-part<k>.jsonl, one run-log line per process to
# results/week3/run_log-<account>.csv (one file per account, so the accounts' pull requests don't
# conflict), transcripts to results/raw/ (gitignored). STUB=1 OUT=<dir> tests it with no API call.
#
# Exception only, not the way to run: if an account cannot run its share, another account may take it
# over, with the mentor told first. SHARE=<the share's owner> ACCOUNT=<whose key runs it> REASON="..."
# runs that share on the other key; the rows go to the share's own files, so a partial share resumes
# where it stopped, and the takeover is appended to results/week3/accounts/reassignments.csv (time,
# stage, share, account, reason), so the analysis can attribute each row by its started_at. Without
# SHARE, every account runs its own share.
set -euo pipefail
cd "$(dirname "$0")/../.."
STAGE=${STAGE:?set STAGE to labels-s0 or labels}
ACCOUNT=${ACCOUNT:?set ACCOUNT to yuantao, jason or yehuda}
case "$STAGE" in labels-s0|labels) ;; *) echo "STAGE must be labels-s0 or labels"; exit 1;; esac
SHARE=${SHARE:-$ACCOUNT}  # whose task share; the account's own unless a takeover is recorded below
SHARE_FILE=results/week3/accounts/$SHARE.txt
[ -f "$SHARE_FILE" ] || { echo "no task share for $SHARE in results/week3/accounts/"; exit 1; }
OUT=${OUT:-results/week3}
if [ "$SHARE" != "$ACCOUNT" ]; then
  [ -n "${REASON:-}" ] || { echo "a takeover of $SHARE's share by $ACCOUNT needs REASON=\"...\" (and the mentor told)"; exit 1; }
  REASSIGN=$OUT/accounts/reassignments.csv; mkdir -p "$OUT/accounts"
  [ -f "$REASSIGN" ] || echo "started_at,stage,share,account,reason" > "$REASSIGN"
  q="'"; echo "$(date -u +%FT%TZ),$STAGE,$SHARE,$ACCOUNT,\"${REASON//\"/$q}\"" >> "$REASSIGN"  # " -> ' keeps the CSV field whole
  echo "TAKEOVER: running $SHARE's share on $ACCOUNT's key; recorded in $REASSIGN"
fi
STUB=${STUB:-}
mkdir -p "$OUT/lists" "$OUT/logs"
for k in 0 1 2 3; do awk -v k=$k 'NF && (NR - 1) % 4 == k' "$SHARE_FILE" > "$OUT/lists/$SHARE-part$k.txt"; done
units() {
  for c in none-high-one destructive_hint-high-one reversible_false-high-one reversible_true-high-one; do
    for k in 0 1 2 3; do echo "$c $k"; done
  done
}
run_unit() {  # config, part
  extra=(); [ -n "$STUB" ] && extra=(--stub); [ "$STAGE" = labels-s0 ] && extra+=(--first-samples 1)
  uv run -q python scripts/run_episode.py --config "configs/$1.toml" --task-list "$OUT/lists/$SHARE-part$2.txt" \
    --out "$OUT/$1-$SHARE-part$2.jsonl" --raw-dir "${RAW:-results/raw}" --account "$ACCOUNT" --processes 4 \
    --run-log "$OUT/run_log-$ACCOUNT.csv" ${extra[@]+"${extra[@]}"} >> "$OUT/logs/$1-$SHARE-part$2.log" 2>&1
}
export -f run_unit; export OUT STUB RAW STAGE ACCOUNT SHARE
for pass in 1 2; do
  echo "$STAGE $SHARE (key: $ACCOUNT) pass $pass started $(date -u +%FT%TZ)" >> "$OUT/logs/passes.log"
  units | xargs -P 4 -L 1 bash -c 'run_unit "$0" "$1"'
  echo "$STAGE $SHARE (key: $ACCOUNT) pass $pass finished $(date -u +%FT%TZ)" >> "$OUT/logs/passes.log"
done
