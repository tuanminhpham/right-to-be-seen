# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Ensure the offline card embeds exactly the checked experiment."""
import unittest

from demo.src.build_card import ROOT, render


class CardTest(unittest.TestCase):
    def test_card_matches_csv(self):
        built = render()
        self.assertEqual(built, (ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertNotIn("__PAIRS__", built)
        self.assertNotIn("https://", built)
        self.assertNotIn("http://", built)
        self.assertIn("AI-generated synthetic data", built)
        self.assertIn("Dữ liệu mô phỏng do AI tạo", built)
