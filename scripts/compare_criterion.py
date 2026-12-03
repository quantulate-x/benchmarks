#!/usr/bin/env python3
"""Summarize paired QSim measurement-cache Criterion estimates as Markdown."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

WORKLOADS = (
    ("Repeated measurements / 8", "cache_disabled/8", "cache_enabled/8"),
    ("Repeated measurements / 64", "cache_disabled/64", "cache_enabled/64"),
    ("Repeated measurements / 256", "cache_disabled/256", "cache_enabled/256"),
    ("GHZ measurement / 16 qubits", "cache_disabled_ghz/16", "cache_enabled_ghz/16"),
    ("GHZ measurement / 64 qubits", "cache_disabled_ghz/64", "cache_enabled_ghz/64"),
    ("GHZ measurement / 256 qubits", "cache_disabled_ghz/256", "cache_enabled_ghz/256"),
)
GROUP = Path("qsim/measurement_cache_comparison")


def load_mean(path: Path) -> tuple[float, float, float]:
    estimates_path = path / "new" / "estimates.json"
    try:
        payload: Any = json.loads(estimates_path.read_text(encoding="utf-8"))
        mean = payload["mean"]
        point = float(mean["point_estimate"])
        lower = float(mean["confidence_interval"]["lower_bound"])
        upper = float(mean["confidence_interval"]["upper_bound"])
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Cannot read valid Criterion mean estimates at {estimates_path}: {exc}") from exc

    if not all(math.isfinite(value) and value > 0 for value in (point, lower, upper)):
        raise ValueError(f"Non-positive or non-finite estimate in {estimates_path}")
    if lower > point or point > upper:
        raise ValueError(f"Invalid confidence interval in {estimates_path}")
    return point, lower, upper


def analyze(root: Path) -> str:
    rows: list[str] = []
    for label, baseline_id, cached_id in WORKLOADS:
        baseline, baseline_low, baseline_high = load_mean(root / GROUP / baseline_id)
        cached, cached_low, cached_high = load_mean(root / GROUP / cached_id)

        # Conservative interval arithmetic; this is not a paired statistical CI.
        speedup = baseline / cached
        speedup_low = baseline_low / cached_high
        speedup_high = baseline_high / cached_low
        rows.append(
            f"| {label} | {baseline / 1_000_000:.6f} | {cached / 1_000_000:.6f} "
            f"| {speedup:.3f}x | {speedup_low:.3f}x–{speedup_high:.3f}x |"
        )

    return "\n".join(
        [
            "# QSim measurement-cache comparison",
            "",
            "Times are Criterion mean point estimates converted from nanoseconds to milliseconds.",
            "Speedup is cache-disabled mean / cache-enabled mean; values above 1 indicate a faster cached run.",
            "The displayed interval is conservative interval arithmetic over the two independent Criterion mean intervals, not a paired confidence interval or a formal significance test.",
            "",
            "| Workload | Cache disabled (ms) | Cache enabled (ms) | Speedup | Conservative interval |",
            "| --- | ---: | ---: | ---: | ---: |",
            *rows,
            "",
            "Interpret results only for these workloads, revisions, toolchain, and runner. Do not generalize from this comparison alone.",
            "",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--criterion-dir", type=Path, default=Path("target/criterion"))
    parser.add_argument("--output", type=Path, help="Write Markdown to this path instead of stdout")
    args = parser.parse_args()

    try:
        report = analyze(args.criterion_dir)
    except ValueError as exc:
        parser.error(str(exc))

    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
