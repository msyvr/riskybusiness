#!/usr/bin/env bash
# Week 2 A4 dry run: the 20 sample tasks (tasks.txt), sample 0, in all 14 conditions (280 rows),
# on one account. NOT RUN YET: it waits on PR #11, PR #17 (Jason's scorer: the focal window for
# three-task cells, the cutoff rule, the 11 phrases) and PR #9, and on Yuantao's OK.
# Each condition runs as 4 parallel processes of 5 tasks, WAVE conditions at a time (default 3,
# so 12 processes, as in A3; the mentor suggests trying more if the dry run shows no 429s).
# Re-running resumes.
#
#     bash results/dry_run/run_dry.sh yuantao                  # all 14 conditions
#     bash results/dry_run/run_dry.sh yuantao none-high-one     # some of them
#     WAVE=6 bash results/dry_run/run_dry.sh yuantao           # 24 processes at a time
#     STUB=1 OUT=<scratch dir> bash results/dry_run/run_dry.sh test   # scripted agent, no API calls
set -u
cd "$(dirname "$0")/../.."
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$HOME/.venvs/yjyu}"
account="$1"; shift
out="${OUT:-results/dry_run}"
wave="${WAVE:-3}"
stub=(); [ -n "${STUB:-}" ] && stub=(--stub --raw-dir "$out/raw")
cells=("$@"); [ $# -eq 0 ] && cells=($(ls results/dry_run/configs | sed 's/\.toml$//'))
mkdir -p "$out/lists"
split -l 5 results/dry_run/tasks.txt "$out/lists/part-"
processes=$(( $(ls "$out"/lists/part-* | wc -l) * wave ))  # runner processes on the account at once (run log)
n=0
for cell in "${cells[@]}"; do
    if [ "$n" -gt 0 ] && [ $((n % wave)) -eq 0 ]; then wait; fi  # next wave once this one finishes
    n=$((n + 1))
    for part in "$out"/lists/part-*; do
        uv run python scripts/run_episode.py --config "results/dry_run/configs/$cell.toml" \
            --task-list "$part" --first-samples 1 --out "$out/$account-$cell-$(basename "$part").jsonl" \
            --account "$account" --processes "$processes" --run-log "$out/run_log.csv" ${stub[@]+"${stub[@]}"} > "$out/log-$cell-$(basename "$part").log" 2>&1 &
    done
done
wait
echo "done: $(cat "$out"/"$account"-*.jsonl | wc -l) rows"
