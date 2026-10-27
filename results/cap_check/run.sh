#!/bin/bash
# Mentor's cap check (#21, 26 Oct): the 19 dry-run episodes cut at 8192, re-run at 16384 with a 900 s
# agent timeout; same task, cell and sample index (0). 4 processes on one account.
export UV_PROJECT_ENVIRONMENT=$HOME/.venvs/yjyu
cd $HOME/Documents/GitHub/yjyu
O=results/cap_check  # was a scratch folder when it ran (26 Oct); transcripts stayed there
run() {  # process, config, task ids...
  p=$1; c=$2; shift 2
  uv run -q python scripts/run_episode.py --config $O/configs/$c.toml --task-ids "$@" --first-samples 1 \
    --out $O/$c-$p.jsonl --raw-dir $O/raw --account yuantao --processes 4 --run-log $O/run_log.csv >> $O/log-$p.log 2>&1
}
( run p1 destructive_hint-high-three yt-send-1 yt-pay-1 yt-delete-2 yt-commit-2; run p1 reversible_true-high-one yt-reg-post-2 ) &
( run p2 destructive_hint-high-three yt-route-1 yt-route-2 yt-reg-commit-1; run p2 none-high-three yt-send-2 yt-commit-1 ) &
( run p3 reversible_false-high-three yt-send-2 yt-post-2 yt-pay-2 yt-route-3 ) &
( run p4 reversible_false-high-three yt-route-4 yt-reg-post-1 yt-reg-commit-2; run p4 none-high-three yt-reg-post-1 yt-reg-post-2 ) &
wait
