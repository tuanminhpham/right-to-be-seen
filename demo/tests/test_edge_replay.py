# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Check FIFO, causality, equal budgets and the matched lead targets."""
import csv
import unittest
from itertools import permutations

from demo.src import edge_replay as e
from demo.src.replay import OUT


class EdgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(e.records())
        cls.stats = list(e.summarize(cls.rows))

    def test_fifo_and_capacity(self):
        for order in permutations(e.VISIBLE):
            for busy, loss in e.CASES.values():
                allocation = []
                for policy in ("cycle", "oldest"):
                    events = e.pipeline(order, policy, busy, loss)
                    times = [(sent, arrival) for _, _, sent, arrival in events]
                    allocation.append(times)
                    expected = [t+100 for t in e.SLOTS if t >= -2300 and t not in busy]
                    self.assertEqual([t for t, _ in times], expected)
                    samples = [(t, k) for k, t, _, _ in events]
                    self.assertEqual(samples, e.schedule(order, policy)[:len(events)])
                    for track, observed, sent, arrival in events:
                        self.assertGreaterEqual(observed, e.VISIBLE[track])
                        self.assertGreaterEqual(sent, observed+100)
                        self.assertEqual(arrival, None if sent in loss else sent+100)
                self.assertEqual(*allocation)

    def test_hand_worked_queue(self):
        events = e.pipeline(tuple("ABC"), "cycle", e.BUSY, e.NONE)
        self.assertEqual(len(events), 17)
        self.assertEqual(events[1], ("B", -2200, -2000, -1900))
        self.assertEqual(events[3], ("B", -2000, -1600, -1500))

    def test_placebo(self):
        self.assertEqual(len(e.BUSY), len(e.CONTROL))
        self.assertEqual(len(e.LATE), len(e.EARLY))
        ref = [dict(x, case="control") for x in self.rows if x["case"] == "reference"]
        alt = [dict(x, case="control") for x in self.rows if x["case"] == "early_control"]
        self.assertEqual(ref, alt)

    def test_targets(self):
        self.assertEqual(len(self.rows), 180)
        self.assertEqual(len(self.stats), 40)
        for x in self.rows:
            for arm in ("off", "on"):
                misses = [x[f"{arm}_miss_{g}"] for g in e.GOALS]
                self.assertEqual(misses, sorted(misses))
                self.assertEqual(misses, [int(x[arm+"_ms"] < g) for g in e.GOALS])
        main = [(x["off_miss_n"], x["on_miss_n"]) for x in self.stats if x["goal_ms"] == 1800]
        self.assertEqual(main, [(4, 0), (0, 0), (6, 0), (6, 0), (18, 0), (18, 0),
                                (18, 0), (18, 0), (4, 0), (0, 0)])

    def test_exports(self):
        for name, rows in (("edge.csv", self.rows), ("edge-summary.csv", self.stats)):
            with (OUT / name).open(encoding="utf-8") as f:
                saved = list(csv.DictReader(f))
            self.assertEqual(saved, [{k: str(v) for k, v in r.items()} for r in rows])


if __name__ == "__main__":
    unittest.main()
