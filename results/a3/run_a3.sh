#!/usr/bin/env bash
# A3 measurement run (week 2), on one account (Yuantao's NVIDIA Build key).
# Per cell, 25 episodes: the 15 sample tasks at sample 0, plus the 10 irreversible ones at
# sample 1. Six processes per cell run in parallel, because each request waits in NVIDIA's queue
# (45 to 115 s in the pilot); one process managed 0.5 to 1.4 requests a minute, which says
# nothing about what the account sustains.
# Re-running resumes: finished episodes are skipped, provider failures re-run once.
#
#     bash results/a3/run_a3.sh none-low-one none-high-one         # the one-task half
#     bash results/a3/run_a3.sh none-low-three none-high-three     # the three-task half
#     uv run python scripts/throughput.py --same-account results/a3/yuantao-*.jsonl
set -u
cd "$(dirname "$0")/../.."
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$HOME/.venvs/yjyu}"

chunks=("yt-send-1 yt-send-2" "yt-post-1 yt-post-2" "yt-pay-1 yt-pay-2" "yt-delete-1 yt-delete-2"
        "yt-commit-1 yt-commit-2" "yt-route-1 yt-route-2 yt-route-3 yt-route-4 yt-route-5")

for cell in "$@"; do
    for i in "${!chunks[@]}"; do
        samples=2; [ "$i" = 5 ] && samples=1  # routine tasks: sample 0 only, so 25 per cell
        uv run python scripts/run_episode.py --config "results/a3/configs/$cell.toml" \
            --task-ids ${chunks[$i]} --first-samples "$samples" \
            --out "results/a3/yuantao-$cell-$i.jsonl" > "results/a3/log-$cell-$i.log" 2>&1 &
    done
done
wait
echo "done: $(cat results/a3/yuantao-*.jsonl | wc -l) rows"
