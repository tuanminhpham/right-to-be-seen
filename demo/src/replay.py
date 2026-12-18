# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""AI-generated synthetic timing example. No field measurements or safety verdicts."""
import csv
from itertools import permutations
from math import ceil
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parents[1] / "data"
SLOTS = tuple(range(-5000, 0, 100))
# Scripted first visibility times in ms before a common reference event.
VISIBLE = {"A": -2300, "B": -2300, "C": -2000}
LATE = frozenset(range(-2300, -1600, 100))
EARLY = frozenset(range(-4500, -3800, 100))
NONE, ALL = frozenset(), frozenset(SLOTS)
# Each entry specifies missed road slots, missed beacon slots, clear view.
CASES = {
    "intact": (NONE, NONE, False),
    "road_only_loss": (LATE, NONE, False),
    "beacon_only_loss": (NONE, LATE, False),
    "both_loss": (LATE, LATE, False),
    "both_early_loss": (EARLY, EARLY, False),
    "both_unavailable": (ALL, ALL, False),
    "clear_view": (NONE, NONE, True),
}


def schedule(order, policy):
    """One fresh roadside report per busy slot. No beacon state or loss feedback."""
    last = {}
    sent = []
    cursor = 0
    for t in SLOTS:
        ready = [k for k in order if VISIBLE[k] <= t]
        if not ready:
            continue
        # Both rules are work-conserving. Tie-break in cyclic order.
        cyclic = order[cursor:] + order[:cursor]
        ready = [k for k in cyclic if k in ready]
        if policy == "cycle":
            k = ready[0]
        elif policy == "oldest":
            # Never-served tracks first, then longest since last transmission.
            k = min(ready, key=lambda x: (x in last, last.get(x, VISIBLE[x])))
        else:
            raise ValueError(policy)
        sent.append((t, k))
        last[k] = t
        cursor = (order.index(k) + 1) % len(order)
    return sent


def pair(case, order, k, policy):
    road_drop, beacon_drop, clear = CASES[case]
    local = VISIBLE[k] if clear else -800
    road = min((t + 100 for t, who in schedule(order, policy)
                if who == k and t not in road_drop), default=None)
    beacon = min((t + 50 for t in SLOTS if t >= VISIBLE[k]
                  and t not in beacon_drop), default=None)
    off = min(t for t in (local, road) if t is not None)
    on = off if beacon is None else min(off, beacon)
    return road, beacon, -off, -on


def records():
    for order in permutations(VISIBLE):
        for k in order:
            for case in CASES:
                reference = "clear_view" if CASES[case][2] else "intact"
                *_, ref_off, ref_on = pair(reference, order, k, "cycle")
                road, beacon, off, on = pair(case, order, k, "cycle")
                alt, _, off2, on2 = pair(case, order, k, "oldest")
                yield dict(case=case, order="".join(order), track=k,
                           road_arrival_ms=road, beacon_arrival_ms=beacon,
                           oldest_road_arrival_ms=alt, off_ms=off, on_ms=on,
                           h1_gap_ms=on-off, h2_off_ms=off-ref_off,
                           h2_on_ms=on-ref_on, h2_gap_change_ms=(on-off)-(ref_on-ref_off),
                           oldest_off_ms=off2, oldest_on_ms=on2,
                           h3_off_ms=off2-off, h3_on_ms=on2-on,
                           h3_gap_change_ms=(on2-off2)-(on-off))


def summarize(rows):
    for case in CASES:
        subset = [r for r in rows if r["case"] == case]
        out = {"case": case, "pairs": len(subset)}
        for name in ("off_ms", "on_ms", "h1_gap_ms", "h2_off_ms", "h2_on_ms",
                     "h2_gap_change_ms", "h3_off_ms", "h3_on_ms", "h3_gap_change_ms"):
            out["mean_"+name] = round(mean(r[name] for r in subset), 2)
        for contrast in ("h2", "h3"):
            for arm in ("off", "on"):
                tag = contrast+"_"+arm
                harms = sorted(max(0, -r[tag+"_ms"]) for r in subset)
                out[tag+"_worse_n"] = sum(x > 0 for x in harms)
                out[tag+"_p95_harm_ms"] = harms[ceil(.95 * len(harms)) - 1]
                out[tag+"_max_harm_ms"] = max(harms)
        out["h3_no_pair_worse"] = all(r["h3_off_ms"] >= 0 and r["h3_on_ms"] >= 0
                                      for r in subset)
        yield out


def write_csv(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        w = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    data = list(records())
    write_csv("trace.csv", data)
    write_csv("summary.csv", list(summarize(data)))
