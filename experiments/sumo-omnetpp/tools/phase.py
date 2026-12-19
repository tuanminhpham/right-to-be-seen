#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Supplementary sensitivity. Repeat the roadside blackout at six other start times."""

import argparse
import json
from pathlib import Path

from analyze import check, ingest, lead
from run import ARMS, POLICIES, run_block, write


def sweep(root, reuse=False):
    variants = tuple("shift_" + str(i) for i in (-300, -200, -100, 100, 200, 300))
    results = []
    for folder in sorted(root.iterdir(), key=lambda f: f.name):
        if not folder.is_dir() or not folder.name.isdigit():
            continue
        scene = json.loads((folder / "scene.json").read_text())
        if not reuse:
            run_block(folder, scene, variants)
        for rule in POLICIES:
            for case in variants + ("link_loss",):
                offset = int(case[6:]) if case.startswith("shift_") else 0
                x = dict(seed=scene["seed"], policy=rule, start_ms=-2300 + offset)
                for arm in ARMS:
                    events, _ = ingest(folder, case, rule, arm)
                    for k, i, s, t in events:
                        if k in ("road_block", "road_submit"):
                            check(
                                (k == "road_block") == (x["start_ms"] <= t < x["start_ms"] + 700),
                                "Misplaced outage",
                            )
                    val, _, _ = lead(events)
                    x[arm + "_ms"] = val
                    x[arm + "_miss_1500"] = int(val < 1500)
                results.append(x)
    write(root / "phase.csv", results)
    grouped = []
    for t in range(-2600, -1999, 100):
        for rule in POLICIES:
            z = [r for r in results if r["policy"] == rule and r["start_ms"] == t]
            grouped.append(
                dict(
                    start_ms=t,
                    stop_exclusive_ms=t + 700,
                    policy=rule,
                    n=len(z),
                    off_miss_n=sum(r["off_miss_1500"] for r in z),
                    on_miss_n=sum(r["on_miss_1500"] for r in z),
                )
            )
    write(root / "phase-summary.csv", grouped)
    print(len(results), "paired rows including the original outage")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument(
        "--reuse",
        action="store_true",
        help="Score previously generated event logs without simulating",
    )
    a = p.parse_args()
    sweep(a.root.resolve(), a.reuse)
