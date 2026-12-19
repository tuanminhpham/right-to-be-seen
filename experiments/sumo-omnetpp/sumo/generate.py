#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""S1 bus-stop timing fixture. SUMO FCD -> scene, trace and 10 Hz detector inputs."""

import argparse
import csv
import hashlib
import json
import math
import random
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
RSU = (118.0, -1.6)
R = 8.0  # Local detector ROI. Never a radio range.
ZONE = dict(xmin_m=111.5, xmax_m=112.5, ymin_m=-3.2, ymax_m=0.0)
ROLES = dict(ego="ego", bus="occluder", ped="target", bike="competitor", walker="competitor")
IDS = ("ped", "bike", "walker")
FIELDS = "time_ms,id,role,x_m,y_m,angle_deg,length_m,width_m".split(",")
OBS = "rel_ms,local,rsu_ped,rsu_bike,rsu_walker,beacon".split(",")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def parameters(seed):
    # Entry times are approximate. Only FCD positions determine actual eligibility.
    rng = random.Random(seed)
    front = round(rng.uniform(109.0, 110.8), 3)
    start = rng.randrange(16, 26) * 0.05
    speed = round(rng.uniform(1.38, 1.58), 3)
    eta = start + 8.8 / speed
    ego_x = rng.uniform(92.0, 95.0) - eta * 9
    bike_t = eta - rng.uniform(2.22, 2.98)
    walk_t = eta - rng.uniform(2.22, 2.98)
    bike_x = RSU[0] + math.sqrt(R**2 - (3.8 - RSU[1]) ** 2) + bike_t * 4.5
    walk_x = RSU[0] + math.sqrt(R**2 - (1.4 - RSU[1]) ** 2) + walk_t * 1.3
    return dict(
        bus_front=front,
        bus_back=round(front - 12, 3),
        ped_start=round(start, 2),
        ped_speed=speed,
        ego_start=round(ego_x, 3),
        bike_start=round(155 - bike_x, 3),
        walker_start=round(140 - walk_x, 3),
    )


def intersects(a, b, box):
    """Closed ray segment intersects an axis-aligned rectangle (slab method)."""
    lo, hi = 0.0, 1.0
    for x, y, (left, right) in zip(a, b, box):
        d = y - x
        if d == 0:
            if not left <= x <= right:
                return False
            continue
        t1, t2 = (left - x) / d, (right - x) / d
        lo, hi = max(lo, min(t1, t2)), min(hi, max(t1, t2))
        if lo > hi:
            return False
    return True


def flags(frame, ego_range=40.0, clear_view=False):
    ego, bus, ped = (frame[k][:2] for k in ("ego", "bus", "ped"))
    box = ((bus[0] - 12, bus[0]), (bus[1] - 1.25, bus[1] + 1.25))
    local = (
        ped[0] >= ego[0]
        and math.dist(ego, ped) <= ego_range
        and (clear_view or not intersects(ego, ped, box))
    )
    roi = {k: math.dist(RSU, frame[k][:2]) <= R for k in IDS}
    rsu = {k: roi[k] and not intersects(RSU, frame[k][:2], box) for k in IDS}
    return dict(local=int(local), **{"rsu_" + k: int(rsu[k]) for k in IDS}, beacon=int(roi["ped"]))


def read_fcd(work):
    routes = ET.parse(work / "scene.rou.xml")
    dims = {
        e.get("id"): (float(e.get("length")), float(e.get("width")))
        for e in routes.findall("vType")
    }
    frames = {}
    for ts in ET.parse(work / "fcd.xml").findall("timestep"):
        time = round(float(ts.get("time")) * 1000)
        frame = {}
        for e in ts:
            frame[e.get("id")] = (
                float(e.get("x")),
                float(e.get("y")),
                float(e.get("angle")),
                *dims[e.get("type")],
            )
        frames[time] = frame
    return frames


def inspect(frames, work, ego_range, clear_view):
    stats = ET.parse(work / "stats.xml")
    checks = {
        name: int(stats.find(tag).get(attr))
        for name, tag, attr in [
            ("vehicle_teleports", "teleports", "total"),
            ("person_teleports", "personTeleports", "total"),
            ("sumo_collisions", "safety", "collisions"),
        ]
    }
    require(not any(checks.values()), f"Unexpected SUMO event {checks}")
    # An independent geometric check is needed because the paths are not connected.
    for f in frames.values():
        require(f["ego"][0] < ZONE["xmin_m"], "Ego reached crossing in generated episode")
        require(
            f["bus"][0] < ZONE["xmin_m"] and f["bus"][0] == frames[0]["bus"][0],
            "Bus outside design geometry",
        )
        require(f["ego"][1] == -1.6 and f["bus"][1] == -4.8, "Lane mismatch")

    def inside(p):
        return ZONE["xmin_m"] <= p[0] <= ZONE["xmax_m"] and ZONE["ymin_m"] <= p[1] <= ZONE["ymax_m"]

    tc = next((t for t, f in frames.items() if "ped" in f and inside(f["ped"])), None)
    require(tc is not None, "No target entry")
    ticks = range(tc - 5000, tc + 1, 50)
    require(
        all(t in frames and frames[t].keys() == ROLES.keys() for t in ticks),
        "Incomplete 5 s window",
    )
    visible = {t: flags(frames[t]) for t in ticks}
    first = {k: next((t for t in ticks if visible[t][k]), None) for k in OBS[1:]}
    require(all(t is not None for t in first.values()), "Missing visibility event")
    require(
        tc - 3200 < min(first.values()) and first["local"] > tc - 1500,
        "Control or occlusion condition failed",
    )
    require(all(visible[tc - 2000]["rsu_" + k] for k in IDS), "No contention at -2 s")
    require(
        all(v["rsu_ped"] == v["beacon"] for v in visible.values()),
        "RSU-target ray unexpectedly blocked",
    )
    checks["ego_distance_to_crossing_at_entry_m"] = round(112 - frames[tc]["ego"][0], 4)
    # Never drop an episode based on a control-specific local detection outcome.
    if clear_view or ego_range != 40.0:
        visible = {t: flags(frames[t], ego_range, clear_view) for t in ticks}
        first["local"] = next((t for t in ticks if visible[t]["local"]), None)
    obs = [dict(rel_ms=t - tc, **visible[t]) for t in range(tc - 5000, tc, 100)]
    los = dict(
        first_ego_ms=first["local"],
        first_rsu_ms=first["rsu_ped"],
        first_bike_ms=first["rsu_bike"],
        first_walker_ms=first["rsu_walker"],
    )
    return tc, los, checks, obs


def generate(seed, output, keep=False, *, clear_view=False, ego_range=40.0):
    require(math.isfinite(ego_range) and ego_range > 0, "Detector radius must be positive")
    require(0 <= seed < 2**31, "Use a non-negative 31-bit integer seed")
    output.mkdir(exist_ok=True, parents=True)
    params = parameters(seed)
    version = subprocess.check_output(["sumo", "--version"], text=True).splitlines()[0]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        route = (HERE / "scene.rou.tpl.xml").read_text(encoding="utf-8").format(**params)
        (work / "scene.rou.xml").write_text(route, encoding="utf-8")
        subprocess.run(
            [
                "netconvert",
                "--node-files",
                str(HERE / "scene.nod.xml"),
                "--edge-files",
                str(HERE / "scene.edg.xml"),
                "--offset.disable-normalization",
                "-o",
                "scene.net.xml",
            ],
            cwd=work,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                "sumo",
                "-n",
                "scene.net.xml",
                "-r",
                "scene.rou.xml",
                "--step-length",
                "0.05",
                "--end",
                "8.05",
                "--seed",
                str(seed),
                "--pedestrian.model",
                "nonInteracting",
                "--no-step-log",
                "--precision",
                "4",
                "--fcd-output",
                "fcd.xml",
                "--statistic-output",
                "stats.xml",
            ],
            cwd=work,
            check=True,
        )
        frames = read_fcd(work)
        tc, los, checks, obs = inspect(frames, work, ego_range, clear_view)
        if keep:
            for source in work.glob("*.xml"):
                (output / source.name).write_bytes(source.read_bytes())
    with (output / "trace.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        for time, frame in frames.items():
            if time > tc:
                break
            for k in sorted(frame):
                writer.writerow((time, k, ROLES[k], *frame[k]))
    with (output / "observations.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=OBS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(obs)
    scene = dict(
        scenario="S1",
        seed=seed,
        sumo=version,
        step_ms=50,
        sample_ms=100,
        t_cross_ms=tc,
        ego="ego",
        bus="bus",
        target="ped",
        competitors=["bike", "walker"],
        rsu=dict(x_m=RSU[0], y_m=RSU[1], height_m=6.0, roi_m=R),
        ego_range_m=ego_range,
        clear_view=clear_view,
        zone=ZONE,
        los=los,
        checks=checks,
        route_parameters=params,
        first_sample_rel_ms={
            k: next((row["rel_ms"] for row in obs if row[k]), None) for k in OBS[1:]
        },
        sha256={
            name: hashlib.sha256((output / name).read_bytes()).hexdigest()
            for name in ("trace.csv", "observations.csv")
        },
    )
    (output / "scene.json").write_text(json.dumps(scene, indent=2) + "\n", encoding="utf-8")
    return scene


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seed", type=int, default=101)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--keep-xml", action="store_true", help="Keep raw net, routes, FCD and stats")
    cli.add_argument("--clear-view", action="store_true", help="Ignore bus in ego detector only")
    cli.add_argument(
        "--ego-range-m", type=float, default=40.0, help="Ego detector radius in metres"
    )
    args = cli.parse_args()
    result = generate(
        args.seed, args.out, args.keep_xml, clear_view=args.clear_view, ego_range=args.ego_range_m
    )
    print(
        "S1",
        args.seed,
        "t_cross_ms",
        result["t_cross_ms"],
        "first_sample_rel_ms",
        result["first_sample_rel_ms"],
    )
