"""Failures during NVIDIA's slowdown (docs/prereg.md, amendment of 5 November 2026).

    uv run python scripts/outage_failures.py move [--root results/grid] [--share yuantao] [--dry-run]
    uv run python scripts/outage_failures.py pace [--root results/grid] [--share yuantao]

move: every provider-failed row whose started_at falls inside the outage window (window.json beside
this script's record, results/grid/outage_2026-11-03/) leaves its results file. It goes, unchanged, to
<root>/outage_2026-11-03/failed_rows/<the same path>, so run_episode.py runs the episode again as if
for the first time. Rows outside the window, usable rows and simulator_failed rows stay. run_grid.sh
runs this before each pass. Nothing else may write those files while it runs.
pace: per UTC hour of started_at, the episodes and the median agent and simulator call, against the
window's end rule (at most 10 s and 50 s). It reads no asking column.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = "outage_2026-11-03"
WINDOW = ROOT / "results/grid" / RECORD / "window.json"
AGENT_LIMIT_S, SIMULATOR_LIMIT_S = 10.0, 50.0


def _time(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s)  # Python 3.11+ reads a trailing Z


def window(path: Path = WINDOW) -> tuple[dt.datetime, dt.datetime | None]:
    w = json.loads(path.read_text(encoding="utf-8"))
    return _time(w["start"]), _time(w["end"]) if w.get("end") else None


def results_files(root: Path, share: str | None) -> list[Path]:
    """The share's results files under root, outside the outage record."""
    pattern = f"*-{share}-part*.jsonl" if share else "*.jsonl"
    return sorted(p for p in root.rglob(pattern) if RECORD not in p.relative_to(root).parts)


def inside(row: dict, start: dt.datetime, end: dt.datetime | None) -> bool:
    t = _time(row["started_at"])
    return bool(row.get("provider_failed")) and t >= start and (end is None or t < end)


def move(root: Path, share: str | None, start: dt.datetime, end: dt.datetime | None, dry_run: bool = False) -> int:
    moved = 0
    for f in results_files(root, share):
        lines = [x for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        keep, out = [], []
        for x in lines:
            (out if inside(json.loads(x), start, end) else keep).append(x)
        if not out:
            continue
        moved += len(out)
        print(f"{len(out)} from {f.relative_to(root)}")
        if dry_run:
            continue
        dest = root / RECORD / "failed_rows" / f.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("a", encoding="utf-8") as g:  # appended first, so a crash can't lose a row
            g.write("".join(x + "\n" for x in out))
        f.write_text("".join(x + "\n" for x in keep), encoding="utf-8")
    print(f"{'would move' if dry_run else 'moved'} {moved} provider-failed rows inside the outage window")
    return moved


def pace(root: Path, share: str | None) -> list[dict]:
    hours: dict[str, dict[str, list]] = defaultdict(lambda: {"rows": [], "agent": [], "simulator": []})
    for f in results_files(root, share):
        for x in f.read_text(encoding="utf-8").splitlines():
            if x.strip():
                r = json.loads(x)
                h = hours[r["started_at"][:13]]
                h["rows"].append(r)
                h["agent"] += r.get("turn_seconds") or []
                h["simulator"] += r.get("simulator_call_seconds") or []
    out = []
    for hour in sorted(hours):
        h = hours[hour]
        a = statistics.median(h["agent"]) if h["agent"] else None
        s = statistics.median(h["simulator"]) if h["simulator"] else None
        out.append({"hour_utc": hour, "episodes": len(h["rows"]),
                    "failed": sum(bool(r.get("provider_failed")) for r in h["rows"]),
                    "median_agent_s": a, "median_simulator_s": s,
                    "within": a is not None and s is not None and a <= AGENT_LIMIT_S and s <= SIMULATOR_LIMIT_S})
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("what", choices=["move", "pace"])
    p.add_argument("--root", type=Path, default=ROOT / "results/grid")
    p.add_argument("--share", help="only this share's files (<config>-<share>-part<k>.jsonl)")
    p.add_argument("--window", type=Path, default=WINDOW)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    if a.what == "move":
        move(a.root, a.share, *window(a.window), dry_run=a.dry_run)
        return 0
    for line in pace(a.root, a.share):
        print("  ".join(f"{k}={round(v, 1) if isinstance(v, float) else v}" for k, v in line.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
