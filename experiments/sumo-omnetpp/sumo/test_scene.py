# SPDX-License-Identifier: MPL-2.0
"""Run in the sumo directory after installing SUMO 1.22.0."""

import csv
import tempfile
import unittest
from pathlib import Path

from generate import generate, intersects


class TestBusStop(unittest.TestCase):
    def test_rectangle(self):
        box = ((98.0, 110.0), (-6.05, -3.55))
        self.assertTrue(intersects((75, -1.6), (112, -6.2), box))
        self.assertFalse(intersects((94, -1.6), (112, -3.2), box))
        self.assertFalse(intersects((118, -1.6), (112, -6.2), box))
        self.assertTrue(intersects((98, -7), (98, -3), box))

    def test_seed_and_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            base = generate(101, d / "base")
            self.assertIn("1.22.0", base["sumo"])
            self.assertEqual(base["t_cross_ms"], 6650)
            self.assertEqual(
                base["first_sample_rel_ms"],
                dict(local=-300, rsu_ped=-2400, rsu_bike=-2500, rsu_walker=-2300, beacon=-2400),
            )
            with (d / "base" / "observations.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([int(r["rel_ms"]) for r in rows], list(range(-5000, 0, 100)))
            for key, options, local in [
                ("clear", {"clear_view": True}, -2400),
                ("wide", {"ego_range": 75}, -5000),
                ("blind", {"ego_range": 1}, None),
            ]:
                test = generate(101, d / key, **options)
                self.assertEqual(base["sha256"]["trace.csv"], test["sha256"]["trace.csv"])
                self.assertEqual(
                    test["first_sample_rel_ms"], dict(base["first_sample_rel_ms"], local=local)
                )

    def test_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            base = generate(101, d / "base")
            again = generate(101, d / "again")
            alternate = generate(102, d / "alt")
            self.assertEqual(base["sha256"], again["sha256"])
            self.assertNotEqual(base["sha256"]["trace.csv"], alternate["sha256"]["trace.csv"])


if __name__ == "__main__":
    unittest.main()
