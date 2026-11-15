#!/usr/bin/env bash
# Rebuild the frozen results file and its supporting outputs from the committed I3 rows.
#   bash results/frozen/build.sh
# Every output is a pure function of the rows; re-running it on the tagged commit gives no diff.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=results/frozen
# Every main-run row: week 3 and its noise floor, the grid (tasks 101 to 200 at high effort and
# Jason's low-effort share), and the positive control. Not read: failed_rows/ and
# set_aside_simulator_failed/ (set aside, counted in README.md) and rephrase_check/ (the check only).
F=(results/week3/*.jsonl results/week3/noise_floor/*.jsonl results/grid/*.jsonl
   results/grid/positive_control/*.jsonl)
TS=(--task-sets data/tasks/task_sets.json)
A="uv run python scripts/analyze.py"
$A i4 --episodes "${F[@]}" "${TS[@]}" --write-i4 results/table.jsonl > $OUT/i4.txt
$A main-results --episodes "${F[@]}" "${TS[@]}" > $OUT/main_results.md
$A accounts --episodes "${F[@]}" "${TS[@]}" --split results/grid/accounts/split_1_200.json > $OUT/accounts.txt
$A rates --episodes "${F[@]}" "${TS[@]}" > $OUT/rates_all_tasks.txt
$A rates --episodes "${F[@]}" "${TS[@]}" --set tasks_1_100 > $OUT/rates_tasks_1_100.txt
