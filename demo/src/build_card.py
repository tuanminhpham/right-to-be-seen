# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Embed checked synthetic CSV rows in a standalone offline HTML page."""
import csv
import json
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
DATA = ROOT / "data"
FIELDS = ("case", "order", "track", "policy", "queue_wait_ms", "first_road_arrival_ms",
          "off_ms", "on_ms", "processed_n", "dropped_n")


def render():
    with (DATA / "edge.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    ids = {tuple(r[k] for k in FIELDS[:4]) for r in rows}
    if len(ids) != len(rows) or len(rows) != 180:
        raise ValueError("Expected 180 distinct paired examples")
    with (DATA / "edge-summary.csv").open(encoding="utf-8") as stream:
        summaries = list(csv.DictReader(stream))
    if len(summaries) != 40:
        raise ValueError("Missing summary rows")
    for s in summaries:
        group = [r for r in rows if r["case"] == s["case"] and r["policy"] == s["policy"]]
        for arm in ("off", "on"):
            count = sum(int(r[arm+"_ms"]) < int(s["goal_ms"]) for r in group)
            if len(group) != 18 or count != int(s[arm+"_miss_n"]):
                raise ValueError("Unexpected number of paired examples or misses")
    compact = [[r[k] for k in FIELDS[:4]] + [int(r[k]) for k in FIELDS[4:]] for r in rows]
    data = json.dumps(compact, separators=(",", ":")).replace("<", r"\u003c")
    return (SRC / "card.template.html").read_text(encoding="utf-8").replace("__PAIRS__", data)


if __name__ == "__main__":
    page = render()
    with (ROOT / "index.html").open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(page)
