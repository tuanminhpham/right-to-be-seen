# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Regression tests for the synthetic information timing example."""
import csv
import unittest
from itertools import permutations

from demo.src import replay as r


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(r.records())
        self.summary = {s["case"]: s for s in r.summarize(self.rows)}

    def test_budget_and_causality(self):
        for order in permutations(r.VISIBLE):
            schedules = [r.schedule(order, p) for p in ("cycle", "oldest")]
            expected = list(range(-2300, 0, 100))
            for sent in schedules:
                self.assertEqual([t for t, k in sent], expected)
                self.assertTrue(all(t >= r.VISIBLE[k] for t, k in sent))
            for dropped, _, _ in r.CASES.values():
                counts = [sum(t not in dropped for t, k in sent) for sent in schedules]
                self.assertEqual(*counts)

    def test_hand_calculation(self):
        self.assertEqual(r.pair("intact", tuple("ABC"), "A", "cycle"),
                         (-2200, -2250, 2200, 2250))
        self.assertEqual(r.pair("both_loss", tuple("ABC"), "A", "cycle"),
                         (-1400, -1550, 1400, 1550))

    def test_paired_contrasts(self):
        self.assertEqual(len(self.rows), 126)
        for x in self.rows:
            self.assertGreaterEqual(x["h1_gap_ms"], 0)
            self.assertEqual(x["h2_gap_change_ms"], x["h2_on_ms"]-x["h2_off_ms"])
            self.assertEqual(x["h3_gap_change_ms"], x["h3_on_ms"]-x["h3_off_ms"])
            if x["case"] in ("both_unavailable", "clear_view"):
                self.assertEqual(x["h1_gap_ms"], 0)
            if x["case"] == "both_unavailable":
                self.assertEqual(x["off_ms"], 800)
                self.assertLess(x["h2_on_ms"], 0)
                self.assertLess(x["h2_off_ms"], 0)
            if x["case"] == "both_early_loss":
                self.assertEqual((x["h2_on_ms"], x["h2_off_ms"]), (0, 0))

    def test_gap_changes_in_both_directions(self):
        c = self.summary
        self.assertEqual(len(r.EARLY), len(r.LATE))
        self.assertGreater(c["road_only_loss"]["mean_h2_gap_change_ms"], 0)
        self.assertLess(c["beacon_only_loss"]["mean_h2_gap_change_ms"], 0)
        self.assertEqual(c["both_early_loss"]["mean_h2_gap_change_ms"], 0)

    def test_worst_case_guard(self):
        s = self.summary["road_only_loss"]
        self.assertEqual(s["mean_h3_off_ms"], 0)
        self.assertEqual(s["h3_off_worse_n"], 4)
        self.assertEqual(s["h3_off_max_harm_ms"], 200)
        self.assertFalse(s["h3_no_pair_worse"])
        self.assertTrue(self.summary["intact"]["h3_no_pair_worse"])

    def test_exported_tables(self):
        for name, rows in (("trace.csv", self.rows), ("summary.csv", list(self.summary.values()))):
            with (r.OUT / name).open(encoding="utf-8") as f:
                saved = list(csv.DictReader(f))
            self.assertEqual(saved, [{k: "" if v is None else str(v)
                                      for k, v in x.items()} for x in rows])


if __name__ == "__main__":
    unittest.main()
