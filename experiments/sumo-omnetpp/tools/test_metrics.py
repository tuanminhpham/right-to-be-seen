# SPDX-License-Identifier: MPL-2.0
import unittest

from analyze import lead
from freshness import fresh_at


class TestMetrics(unittest.TestCase):
    def test_empty_and_after(self):
        self.assertEqual(lead([]), (0.0, "none", ""))
        self.assertEqual(lead([("road_rx", 0, -100, 0), ("local", 0, -10, 40)])[1], "none")

    def test_target(self):
        self.assertEqual(lead([("road_rx", 1, -2200, -2100), ("local", 0, -300, -250)])[0], 250)

    def test_deadline(self):
        self.assertEqual(lead([("road_rx", 0, -2000, -1500)])[0], 1500)
        self.assertLess(lead([("road_rx", 0, -1800, -1499.999)])[0], 1500)

    def test_expiry(self):
        self.assertEqual(lead([("road_rx", 0, -2200, -1699)])[1], "none")
        self.assertEqual(lead([("road_rx", 0, -2200, -1700)])[0], 1700)

    def test_mask(self):
        x = [("road_rx", 0, -1800, -1680), ("beacon_rx", 0, -2000, -1935)]
        self.assertEqual((lead(x)[0], lead(x, mask=True)[0]), (1935, 1680))

    def test_at_deadline(self):
        self.assertEqual(fresh_at([("road_rx", 0, -2000, -1500)]), 1)
        self.assertEqual(fresh_at([("road_rx", 0, -2001, -1800)]), 0)
        self.assertEqual(fresh_at([("road_rx", 0, -1800, -1499)]), 0)


if __name__ == "__main__":
    unittest.main()
