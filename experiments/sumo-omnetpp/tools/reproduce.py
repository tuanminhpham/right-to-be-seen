#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Recalculate all nine reference tables offline or compare a new simulation."""

import argparse
import hashlib
import json
import re
import tarfile
import tempfile
from pathlib import Path

from analyze import rescore
from freshness import audit
from paired import paired
from phase import sweep
from run import read

REFERENCE = Path(__file__).resolve().parents[1] / "results"
TABLES = (
    "pairs.csv",
    "summary.csv",
    "contrasts.csv",
    "sensitivity.csv",
    "phase.csv",
    "phase-summary.csv",
    "paired-bootstrap.csv",
    "freshness.csv",
    "freshness-summary.csv",
)
SEEDS = {str(i) for i in range(101, 131)}


def unpack(work):
    """Only write regular files under the expected seed directories."""
    with tarfile.open(REFERENCE / "event-logs.tar.xz", "r:xz") as archive:
        for member in archive:
            seed, _, name = member.name.partition("/")
            if (
                not member.isfile()
                or seed not in SEEDS
                or not re.fullmatch(r"[A-Za-z0-9_-]+\.(csv|dat|ini|json)", name)
            ):
                raise ValueError(f"Unexpected log entry {member.name}")
            folder = work / seed
            folder.mkdir(exist_ok=True)
            with (folder / name).open("xb") as out:
                out.write(archive.extractfile(member).read())
    if {p.name for p in work.iterdir()} != SEEDS:
        raise ValueError("Expected the 30 complete blocks for seeds 101 to 130")
    for seed in SEEDS:
        folder = work / seed
        meta = json.loads((folder / "scene.json").read_text(encoding="utf-8"))
        if meta["seed"] != int(seed):
            raise ValueError(f"Unexpected seed in {folder}")
        for name in ("trace.csv", "observations.csv"):
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != meta["sha256"][name]:
                raise ValueError(f"Changed input {folder / name}")


def compare(work):
    mismatches = []
    for name in TABLES:
        expected = (REFERENCE / name).read_bytes()
        actual = (work / name).read_bytes()
        if expected != actual:
            mismatches.append(name)
            first = next(
                (
                    i
                    for i, (a, b) in enumerate(zip(expected.splitlines(), actual.splitlines()), 1)
                    if a != b
                ),
                None,
            )
            print("DIFF", name, f"at line {first}" if first else "(length or line endings)")
        else:
            print("PASS", name)
    if mismatches:
        raise SystemExit(
            "Check the generated files in "
            + str(work)
            + ". Different tables: "
            + ", ".join(mismatches)
        )
    print("PASS 9/9 tables match byte for byte.")


def smoke(work):
    ref = [r for r in read(REFERENCE / "pairs.csv") if r["seed"] == "101"]
    if len(ref) != 12 or read(work / "pairs.csv") != ref:
        raise SystemExit(
            "Seed 101 differs from the 12 reference pairs. Compare pairs.csv and simulation.log."
        )
    print("PASS seed 101, 24 simulations, 12 matching pairs.")


def verify():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        unpack(work)
        rescore(work)
        sweep(work, True)
        audit(work)
        paired(work)
        compare(work)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument(
        "--compare", type=Path, help="Compare fresh full-run outputs to the published tables."
    )
    group.add_argument("--smoke", type=Path, help="Compare one fresh seed 101 block.")
    opt = ap.parse_args()
    if opt.compare:
        compare(opt.compare)
    elif opt.smoke:
        smoke(opt.smoke)
    else:
        verify()
