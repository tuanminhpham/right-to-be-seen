# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Synthetic FIFO edge budget and link loss experiment, timing only."""
from collections import deque
from itertools import permutations
from statistics import mean

if __package__:
    from .replay import EARLY, LATE, NONE, SLOTS, VISIBLE, schedule, write_csv
else:  # Direct execution via python demo/src/edge_replay.py
    from replay import EARLY, LATE, NONE, SLOTS, VISIBLE, schedule, write_csv

# Six lost processing opportunities around first visibility and a matched placebo.
BUSY = frozenset(range(-2200, -1000, 200))
CONTROL = frozenset(range(-4400, -3200, 200))
CASES = {
    "reference": (NONE, NONE),
    "edge_busy": (BUSY, NONE),
    "link_loss": (NONE, LATE),
    "both": (BUSY, LATE),
    "early_control": (CONTROL, EARLY),
}
GOALS = (1000, 1500, 1800, 2000)


def pipeline(order, policy, busy, loss):
    """One roadside sample per eligible slot, then FIFO compute, then network."""
    inputs = dict(schedule(order, policy))
    pending = deque()
    events = []
    for t in SLOTS:
        if t in inputs:
            pending.append((t, inputs[t]))
        if pending and t not in busy:
            observed, track = pending.popleft()
            sent = t + 100
            arrival = None if sent in loss else sent + 100
            events.append((track, observed, sent, arrival))
    return events


def records():
    for case, (busy, loss) in CASES.items():
        for order in permutations(VISIBLE):
            for policy in ("cycle", "oldest"):
                events = pipeline(order, policy, busy, loss)
                for k in order:
                    first = next((e for e in events if e[0] == k and e[3] is not None
                                  and e[3] < 0), (k, None, None, None))
                    _, observed, sent, arrival = first
                    wait = sent-observed-100 if sent is not None else None
                    off = max(800, -arrival) if arrival is not None else 800
                    on = max(off, -VISIBLE[k] - 50)
                    row = dict(case=case, order="".join(order), track=k, policy=policy,
                               processed_n=len(events), dropped_n=sum(e[3] is None for e in events),
                               first_sample_ms=observed, queue_wait_ms=wait,
                               first_road_arrival_ms=arrival, off_ms=off, on_ms=on, gap_ms=on-off)
                    for goal in GOALS:
                        row[f"off_miss_{goal}"] = int(off < goal)
                        row[f"on_miss_{goal}"] = int(on < goal)
                    yield row


def summarize(rows):
    for case in CASES:
        for policy in ("cycle", "oldest"):
            group = [x for x in rows if x["case"] == case and x["policy"] == policy]
            for goal in GOALS:
                off = sum(x[f"off_miss_{goal}"] for x in group)
                on = sum(x[f"on_miss_{goal}"] for x in group)
                yield dict(case=case, policy=policy, goal_ms=goal, pairs=len(group),
                           off_miss_n=off, on_miss_n=on, paired_excess_misses=off-on,
                           mean_off_ms=round(mean(x["off_ms"] for x in group), 2),
                           mean_on_ms=round(mean(x["on_ms"] for x in group), 2))


if __name__ == "__main__":
    data = list(records())
    write_csv("edge.csv", data)
    write_csv("edge-summary.csv", list(summarize(data)))
