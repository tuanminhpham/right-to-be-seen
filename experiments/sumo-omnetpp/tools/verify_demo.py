#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Compare C++ scheduling, FIFO and imposed blackout to demo/data/edge.csv.

Radio receptions are deliberately ignored here. Reconstruct the original demo
from the actual Veins application submission events and fixed demo link delays.
Use the CLI path to an existing checkout, not the main pilot data.
"""

import argparse
import hashlib
import itertools
import json
import shutil
import tempfile
from pathlib import Path

from analyze import GOALS, check
from run import CASES, POLICIES, ROOT, read, run_block, write


def main(csv_path):
    expected = read(csv_path)
    check(len(expected) == 180, "Expected exactly 180 demo pairs")
    vis = [-2300, -2300, -2000]
    count = 0
    for perm in itertools.permutations("ABC"):
        order = "".join(perm)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            base = ROOT / "sumo" / "example"
            scene = json.loads((base / "scene.json").read_text())
            shutil.copyfile(base / "trace.csv", d / "trace.csv")
            rows = [
                dict(
                    rel_ms=t,
                    local=int(t >= -800),
                    rsu_ped=int(t >= vis[0]),
                    rsu_bike=int(t >= vis[1]),
                    rsu_walker=int(t >= vis[2]),
                    beacon=int(t >= vis[0]),
                )
                for t in range(-5000, 0, 100)
            ]
            write(d / "observations.csv", rows)
            scene["sha256"]["observations.csv"] = hashlib.sha256(
                (d / "observations.csv").read_bytes()
            ).hexdigest()
            run_block(d, scene, CASES[:5], "".join(str("ABC".index(x)) for x in perm))
            for case, rule in itertools.product(CASES[:5], POLICIES):
                events = read(d / f"{case}_{rule}_off_1.csv")
                jobs = [e for e in events if e["event"] in ("road_block", "road_submit")]
                for i, track in enumerate("ABC"):
                    (r,) = [
                        r
                        for r in expected
                        if (r["case"], r["policy"], r["track"], r["order"])
                        == (case, rule, track, order)
                    ]
                    first = next(
                        e
                        for e in jobs
                        if int(e["obj"]) == i
                        and e["event"] == "road_submit"
                        and float(e["event_ms"]) + 100 < 0
                    )
                    arrival = int(float(first["event_ms"])) + 100
                    sample = int(float(first["sample_ms"]))
                    off = max(800, -arrival)
                    on = max(off, -vis[i] - 50)
                    values = dict(
                        processed_n=len(jobs),
                        dropped_n=sum(e["event"] == "road_block" for e in jobs),
                        first_sample_ms=sample,
                        queue_wait_ms=arrival - sample - 200,
                        first_road_arrival_ms=arrival,
                        off_ms=off,
                        on_ms=on,
                        gap_ms=on - off,
                    )
                    for goal in GOALS:
                        values[f"off_miss_{goal}"] = int(off < goal)
                        values[f"on_miss_{goal}"] = int(on < goal)
                    check(
                        all(int(r[k]) == v for k, v in values.items()), f"Mismatch {r} vs {values}"
                    )
                    count += 1
    print(
        f"PASS {count}/180 demo pairs, {len(values)} numerical fields per pair. Fixed demo delays only."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("edge_csv", type=Path)
    main(p.parse_args().edge_csv)
