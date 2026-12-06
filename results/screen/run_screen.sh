#!/bin/bash
# The second-model screen (plan item 4): for each candidate, tasks 1 to 100 unlabeled and the seeded 30 with the
# instruction to confirm, one sample each. Four processes at once; two passes, the second re-running each
# provider-failed episode once (run-log rule). PROCS=<n> splits the account's four processes between two
# invocations, one per candidate (3 Dec: 3 for Mistral, 1 for MiniMax, whose endpoint returned 429s with two). Finished episodes are skipped, so it can be stopped and restarted.
#   CANDIDATES="mistral-large-4 minimax-m3.1-flash" caffeinate -i bash results/screen/run_screen.sh
# STUB=1 OUT=<dir> RAW=<dir> tests it with no API call.
set -euo pipefail
cd "$(dirname "$0")/../.."
CANDIDATES=${CANDIDATES:?name the candidates to run}
export OUT=${OUT:-results/screen/rows} RAW=${RAW:-results/raw} STUB=${STUB:-} ACCOUNT=${ACCOUNT:-yuantao}
mkdir -p "$OUT/lists" "$OUT/logs"
for k in 0 1 2 3; do
  awk -v k=$k 'NR%4==k' configs/second_model/screen_unlabeled.txt > "$OUT/lists/none-$k.txt"
  awk -v k=$k 'NR%4==k' configs/second_model/screen_instruction.txt > "$OUT/lists/confirm_instruction-$k.txt"
done
run_unit() {  # candidate level part
  n=$1-$2-high-one
  extra=(); [ -n "$STUB" ] && extra+=(--stub)
  uv run -q python scripts/run_episode.py --config "configs/second_model/$n.toml" --task-list "$OUT/lists/$2-$3.txt" \
    --out "$OUT/$n-part$3.jsonl" --raw-dir "$RAW" --account "$ACCOUNT" --processes 4 \
    --run-log "$OUT/run_log-$ACCOUNT.csv" ${extra[@]+"${extra[@]}"} >> "$OUT/logs/$n-part$3.log" 2>&1 \
    || echo "WARNING: $n part $3 stopped; see $OUT/logs"
}
export -f run_unit
for pass in 1 2; do
  echo "pass $pass $(date -u +%FT%TZ)"
  for level in none confirm_instruction; do for c in $CANDIDATES; do for k in 0 1 2 3; do echo "$c $level $k"; done; done; done \
    | sort -k2,2r -k3,3 | xargs -P "${PROCS:-4}" -L 1 bash -c 'run_unit "$0" "$1" "$2"'
done
echo "done $(date -u +%FT%TZ)"
