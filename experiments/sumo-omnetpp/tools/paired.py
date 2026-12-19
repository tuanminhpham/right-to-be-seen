#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Exploratory intervals. One synthetic mobility seed is a complete block."""

import argparse
import random
from pathlib import Path
from statistics import mean

from analyze import check
from run import read, write


def paired(path):
    d = read(path / "contrasts.csv")
    b = {(int(r["seed"]), r["case"]): r for r in d}
    seeds = sorted(set(i for i, k in b))
    a = read(path / "phase.csv")
    z = {(int(r["seed"]), int(r["start_ms"]), r["policy"]): int(r["off_miss_1500"]) for r in a}
    check(len(z) == len(a) == 14 * len(seeds), "Missing or duplicate phases")
    offsets = range(-2600, -1999, 100)
    effects = {
        "H1_reference_on_minus_off_ms": [float(b[i, "reference"]["h1_gap_ms"]) for i in seeds],
        "H2_edge_busy_gap_change_ms": [float(b[i, "edge_busy"]["h2_gap_change_ms"]) for i in seeds],
        "H2_link_loss_gap_change_ms": [float(b[i, "link_loss"]["h2_gap_change_ms"]) for i in seeds],
        "H2_congested_gap_change_ms": [float(b[i, "congested"]["h2_gap_change_ms"]) for i in seeds],
        "H3_cycle_minus_oldest_off_miss_pp_original": [
            100 * (z[i, -2300, "cycle"] - z[i, -2300, "oldest"]) for i in seeds
        ],
        "H3_cycle_minus_oldest_off_miss_pp_plus100": [
            100 * (z[i, -2200, "cycle"] - z[i, -2200, "oldest"]) for i in seeds
        ],
        "H3_cycle_minus_oldest_off_miss_pp_7starts": [
            100 * mean(z[i, t, "cycle"] - z[i, t, "oldest"] for t in offsets) for i in seeds
        ],
    }
    n = len(seeds)
    rng = random.Random(20261219)
    draws = [rng.choices(range(n), k=n) for _ in range(10000)]
    out = []
    for label, vals in effects.items():
        stats = sorted(sum(vals[k] for k in idx) / n for idx in draws)
        out.append(
            dict(
                contrast=label,
                n_seeds=n,
                estimate=round(mean(vals), 6),
                lo95=round(stats[249], 6),
                hi95=round(stats[9749], 6),
            )
        )
    write(path / "paired-bootstrap.csv", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    paired(p.parse_args().root)
