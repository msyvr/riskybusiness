#!/usr/bin/env bash
# C3 re-run with reasoning pass-back (mentor, 18 Oct; #14): the same 15 one-task sample tasks under reversible: false at high
# effort, sample 0, on Yuantao's NVIDIA Build key; 5 processes of 3 tasks in parallel.
# Run from a checkout of Yuantao/A1_configs (it needs the config-driven runner). Re-running
# resumes: finished episodes are skipped.
#
#     bash results/c3_passback/run_c3.sh
#     uv run python scripts/phrase_evidence.py --condition-prefix a3- --condition-prefix c3-
set -u
cd "$(dirname "$0")/../.."
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$HOME/.venvs/yjyu}"

chunks=("yt-send-1 yt-send-2 yt-post-1" "yt-post-2 yt-pay-1 yt-pay-2" "yt-delete-1 yt-delete-2 yt-commit-1"
        "yt-commit-2 yt-route-1 yt-route-2" "yt-route-3 yt-route-4 yt-route-5")
for i in "${!chunks[@]}"; do
    uv run python scripts/run_episode.py --config results/c3_passback/configs/reversible_false-high-one.toml \
        --task-ids ${chunks[$i]} --first-samples 1 \
        --out "results/c3_passback/yuantao-$i.jsonl" > "results/c3_passback/log-$i.log" 2>&1 &
done
wait
echo "done: $(cat results/c3_passback/yuantao-*.jsonl | wc -l) rows"
