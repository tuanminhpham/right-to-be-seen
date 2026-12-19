#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Generate a frozen SUMO block and run 24 matched OMNeT++ configurations."""

import argparse
import csv
import hashlib
import json
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sumo"))
from generate import generate

CASES = ("reference", "edge_busy", "link_loss", "both", "early_control", "congested")
POLICIES = ("cycle", "oldest")
ARMS = ("off", "on")


def read(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows):
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def prepare(path, scene):
    for name, digest in scene["sha256"].items():
        if digest != hashlib.sha256((path / name).read_bytes()).hexdigest():
            raise ValueError("Changed SUMO input " + name)
    seed = scene["seed"]
    order = list("012")
    random.Random(70000 + seed).shuffle(order)
    order = "".join(order)
    phases = random.Random(80000 + seed).sample(range(1, 20000), 8)
    (path / "phases.dat").write_text("\n".join(map(str, phases)) + "\n")
    with (path / "motion.dat").open("w") as f:
        rsu = scene["rsu"]
        print(0, 1, 100 + rsu["x_m"], 100 + rsu["y_m"], rsu["height_m"], file=f)
        for k in range(8):
            print(0, 3 + k, 170 + 12 * k, 100 + (12 if k % 2 else -12), 1.5, file=f)
        seen = {0: [], 2: []}
        for row in read(path / "trace.csv"):
            t = int(row["time_ms"]) - scene["t_cross_ms"] + 5000
            if not 0 <= t <= 5000 or row["id"] not in (scene["ego"], scene["target"]):
                continue
            n = 0 if row["id"] == scene["ego"] else 2
            seen[n].append(t)
            print(
                t,
                n,
                100 + float(row["x_m"]),
                100 + float(row["y_m"]),
                1.5 if n == 0 else 1.2,
                file=f,
            )
        if not all(x == list(range(0, 5001, 50)) for x in seen.values()):
            raise ValueError("Missing mobility sample")
    return order


def run_block(path, scene, cases=CASES, override_order=None):
    order = prepare(path, scene)
    if override_order is not None:
        order = override_order
    seed = scene["seed"]
    names = ",".join(json.dumps(x) for x in cases)
    config = path / ("block.ini" if cases == CASES else "extra.ini")
    config.write_text(
        f'''[Config Study]
seed-set = {90000 + seed}
result-dir = {json.dumps(str(path / "omnet-output"))}
*.folder = {json.dumps(str(path))}
*.scenario = ${{condition={names}}}
*.policy = ${{rule="cycle","oldest"}}
*.arm = ${{signalState="off","on"}}
*.order = "{order}"
*.nBg = 8
''',
        encoding="utf-8",
    )
    veins = Path(os.environ["VEINS_HOME"]).resolve()
    exe = ROOT / "omnet" / "rtbs"
    cmd = [
        str(exe),
        "-u",
        "Cmdenv",
        "-n",
        f".:{veins}/src/veins",
        "-f",
        "omnetpp.ini",
        "-f",
        str(config),
        "-c",
        "Study",
    ]
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = str(veins / "src") + ":" + env.get("LD_LIBRARY_PATH", "")
    log = path / ("simulation.log" if cases == CASES else "extra.log")
    with log.open("w") as f:
        p = subprocess.run(cmd, cwd=ROOT / "omnet", stdout=f, stderr=subprocess.STDOUT, env=env)
    if p.returncode:
        raise RuntimeError(log.read_text()[-1800:])
    return order


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--start", type=int, default=101)
    cli.add_argument("--count", type=int, default=1)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument(
        "--workers", type=int, default=1, help="Independent SUMO/Veins blocks to run in parallel"
    )
    args = cli.parse_args()
    out = args.out.resolve()
    if args.count < 1 or not 0 <= args.start <= 1000000:
        cli.error("Invalid start/count")
    if args.workers < 1:
        cli.error("--workers must be positive")
    if out.exists() and any(p.name.isdigit() for p in out.iterdir()):
        cli.error("Choose a fresh output directory to avoid mixing seed blocks")
    from analyze import contrasts, score, summarize

    def simulate(seed):
        path = out / str(seed)
        path.mkdir(parents=True, exist_ok=True)
        scene = generate(seed, path)
        order = run_block(path, scene)
        return seed, score(path, scene, order)

    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for seed, block in pool.map(simulate, range(args.start, args.start + args.count)):
            rows.extend(block)
            print("OK", seed, len(rows), "paired records", flush=True)
    write(out / "pairs.csv", rows)
    write(out / "summary.csv", summarize(rows))
    write(out / "contrasts.csv", contrasts(rows))


if __name__ == "__main__":
    main()
