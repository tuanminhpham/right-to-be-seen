#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Score eligible first arrivals, both directions of harm and paired policy effects."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from run import ARMS, CASES, POLICIES, read, write

GOALS = (1000, 1500, 1800, 2000)


def check(test, msg):
    if not test:
        raise ValueError(msg)


def ingest(path, case, rule, arm):
    events = []
    cb = []
    for n in range(3):
        rows = read(path / f"{case}_{rule}_{arm}_{n}.csv")
        check(rows and rows[-1]["event"] == "cbr", "Truncated simulation data")
        cb.append(float(rows[-1]["event_ms"]))
        for r in rows[:-1]:
            obj = int(r["obj"])
            s = float(r["sample_ms"])
            t = float(r["event_ms"])
            check(s <= t, "Noncausal timing")
            events.append((r["event"], obj, s, t))
    check(all(0 <= x <= 1 for x in cb), "CBR outside [0,1]")
    if arm == "off":
        check(not any("beacon" in e[0] for e in events), "OFF leaked beacon")
    for kind, obj, s, t in events:
        if kind.endswith("_rx"):
            check(
                any(
                    k == kind[:-2] + "submit" and i == obj and a == s and b <= t
                    for k, i, a, b in events
                ),
                "RX has no matching submit",
            )
    return events, cb


def lead(events, ttl=500, mask=False):
    options = [
        (t, k, t - s)
        for k, i, s, t in events
        if i == 0
        and (k in ("local", "road_rx") or (k == "beacon_rx" and not mask))
        and t < 0
        and 0 <= t - s <= ttl
    ]
    if not options:
        return 0.0, "none", ""
    t, k, age = min(options)
    return -t, k, round(age, 9)


def local_control(path, scene, radius, clear):
    from generate import flags

    frames = defaultdict(dict)
    for r in read(path / "trace.csv"):
        t = int(r["time_ms"]) - scene["t_cross_ms"]
        if -5000 <= t < 0 and t % 100 == 0:
            frames[t][r["id"]] = (float(r["x_m"]), float(r["y_m"]))
    return [("local", 0, t, t + 50) for t, f in frames.items() if flags(f, radius, clear)["local"]]


def score(path, scene, order, ttl=500, local=None):
    rows = []
    cache = {}
    schedules = {}
    budgets = {}
    for case in CASES:
        for rule in POLICIES:
            row = dict(
                seed=scene["seed"],
                case=case,
                policy=rule,
                order=order,
                trace_sha256=scene["sha256"]["trace.csv"],
                t_cross_ms=scene["t_cross_ms"],
                ttl_ms=ttl,
            )
            for arm in ARMS:
                events, cb = ingest(path, case, rule, arm)
                if local is not None:
                    events = [e for e in events if e[0] != "local"] + local
                if case == "reference":
                    cache[rule, arm] = events, cb
                if case == "early_control":
                    check((events, cb) == cache[rule, arm], "Early placebo failed")
                schedule = [(s, i) for k, i, s, t in events if k == "select"]
                check(
                    schedule == schedules.setdefault(rule, schedule),
                    "Scheduler sees network or beacon state",
                )
                completed = [e for e in events if e[0] in ("road_block", "road_submit")]
                budget = (
                    len(schedule),
                    len(completed),
                    sum(e[0] == "road_block" for e in completed),
                )
                check(budget == budgets.setdefault(case, budget), "Service budgets differ")
                row["selected_n"], row["completed_n"], row["blocked_n"] = budget
                for j, key in enumerate(("ego", "rsu")):
                    row[f"{arm}_cbr_{key}"] = cb[j]
                for k in ("road_submit", "road_rx", "beacon_submit", "beacon_rx"):
                    row[f"{arm}_{k}_n"] = sum(e[0] == k for e in events)
                row[f"{arm}_stale_road_target_n"] = sum(
                    k == "road_rx" and i == 0 and t < 0 and t - s > ttl for k, i, s, t in events
                )
                val, src, age = lead(events, ttl)
                row[f"{arm}_ms"] = val
                row[f"{arm}_source"] = src
                row[f"{arm}_age_ms"] = age
                row[f"{arm}_no_valid"] = int(src == "none")
                if arm == "on":
                    row["masked_ms"] = lead(events, ttl, True)[0]
                    check(
                        val >= row["masked_ms"], "Information cannot hurt within a fixed packet log"
                    )
            row["gap_ms"] = round(row["on_ms"] - row["off_ms"], 9)
            row["information_ms"] = round(row["on_ms"] - row["masked_ms"], 9)
            row["load_ms"] = round(row["masked_ms"] - row["off_ms"], 9)
            for g in GOALS:
                for a in ("off", "on", "masked"):
                    row[f"{a}_miss_{g}"] = int(row[a + "_ms"] < g)
            rows.append(row)
    a, b = (schedules[k] for k in POLICIES)
    check([t for t, i in a] == [t for t, i in b], "Different eligible slots")
    diff = sum(x != y for x, y in zip(a, b))
    for r in rows:
        r["different_slots_n"] = diff
    return rows


def summarize(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["case"], r["policy"]].append(r)
    result = []
    for (case, rule), rr in groups.items():
        for g in GOALS:
            off = [r[f"off_miss_{g}"] for r in rr]
            on = [r[f"on_miss_{g}"] for r in rr]
            n = len(rr)
            result.append(
                dict(
                    case=case,
                    policy=rule,
                    goal_ms=g,
                    n=n,
                    off_miss_n=sum(off),
                    on_miss_n=sum(on),
                    masked_miss_n=sum(r[f"masked_miss_{g}"] for r in rr),
                    helped_n=sum(x > y for x, y in zip(off, on)),
                    hurt_n=sum(x < y for x, y in zip(off, on)),
                    gap_pp=round(100 * (sum(off) - sum(on)) / n, 3),
                    off_no_valid_n=sum(r["off_no_valid"] for r in rr),
                    on_no_valid_n=sum(r["on_no_valid"] for r in rr),
                    **{
                        "mean_" + k: round(mean(r[k] for r in rr), 6)
                        for k in (
                            "off_ms",
                            "on_ms",
                            "gap_ms",
                            "information_ms",
                            "load_ms",
                            "off_cbr_ego",
                            "on_cbr_ego",
                            "off_cbr_rsu",
                            "on_cbr_rsu",
                            "different_slots_n",
                            "selected_n",
                        )
                    },
                    median_gap_ms=round(median(r["gap_ms"] for r in rr), 6),
                )
            )
    return result


def contrasts(rows, goal=1500):
    by = {(r["seed"], r["case"], r["policy"]): r for r in rows}
    out = []
    for seed in sorted({r["seed"] for r in rows}):
        for case in CASES:
            a, b = (by[seed, case, k] for k in POLICIES)
            ref = by[seed, "reference", "cycle"]

            def gap(r):
                return r[f"off_miss_{goal}"] - r[f"on_miss_{goal}"]

            out.append(
                dict(
                    seed=seed,
                    case=case,
                    goal_ms=goal,
                    h1_gap_ms=a["gap_ms"],
                    h1_miss_gap=gap(a),
                    h2_gap_change_ms=round(a["gap_ms"] - ref["gap_ms"], 9),
                    h2_miss_change=gap(a) - gap(ref),
                    h3_gap_reduction=gap(a) - gap(b),
                    **{
                        f"h3_{arm}_miss_reduction": a[f"{arm}_miss_{goal}"]
                        - b[f"{arm}_miss_{goal}"]
                        for arm in ARMS
                    },
                    **{
                        f"h3_{arm}_gain_ms": round(b[arm + "_ms"] - a[arm + "_ms"], 9)
                        for arm in ARMS
                    },
                )
            )
    return out


def rescore(root):
    paths = sorted(
        [p for p in root.iterdir() if p.is_dir() and p.name.isdigit()], key=lambda x: int(x.name)
    )
    check(paths, "No simulation folders found")
    options = [
        ("main", 500, None),
        ("ttl250", 250, None),
        ("ttl1000", 1000, None),
        ("clear40", 500, (40, True)),
        ("range75", 500, (75, False)),
    ]
    allrows = defaultdict(list)
    for path in paths:
        scene = json.loads((path / "scene.json").read_text())
        order = json.loads(
            next(
                line.split("=", 1)[1]
                for line in (path / "block.ini").read_text().splitlines()
                if line.startswith("*.order")
            )
        )
        for key, ttl, ctrl in options:
            local = local_control(path, scene, *ctrl) if ctrl else None
            allrows[key].extend(score(path, scene, order, ttl, local))
    write(root / "pairs.csv", allrows["main"])
    write(root / "summary.csv", summarize(allrows["main"]))
    write(root / "contrasts.csv", contrasts(allrows["main"]))
    write(
        root / "sensitivity.csv",
        [dict(variant=k, **r) for k, rows in allrows.items() for r in summarize(rows)],
    )
    print("Validated", len(paths), "blocks,", len(allrows["main"]) * 2, "OMNeT++ runs")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    rescore(cli.parse_args().root)
